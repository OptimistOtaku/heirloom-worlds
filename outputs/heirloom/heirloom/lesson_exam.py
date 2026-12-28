"""Keep outcome keys entirely on the examiner's side of the process boundary."""
from hashlib import sha256
import struct
import zlib

from . import recipient
from .corrections import require


class Exam:
    def __init__(self,content,lengths,base,schema):
        raw = zlib.decompress(content)
        self.lengths = lengths
        self.n = sum(lengths)
        require(len(lengths)==3052 and min(lengths)>0 and len(raw)==9*self.n and self.n==430179)
        self.base,self.schema = base,schema
        # Observations carry two action slots. If out of scope the alternative is disabled.
        self.labels = raw[self.n*8:]
        require(set(self.labels)=={0,1,2})
        fmt = struct.Struct("<QHH")
        stream = bytearray(fmt.size*self.n)
        for i,(flags,) in enumerate(struct.iter_unpack("<Q",raw[:self.n*8])):
            valid = flags!=1<<63
            require(not valid or flags<1<<52)
            require(valid or self.labels[i]!=2)
            fmt.pack_into(stream,i*fmt.size,flags if valid else 0,0,int(valid))
        self.observations = bytes(stream)
        self.control = recipient.packet(base,schema,[])

    def run(self,packet):
        return recipient.run(packet,self.observations,base_version=self.base,schema=self.schema)

    def compare(self,packet):
        before,after = self.run(self.control),self.run(packet)
        require(before==bytes(self.n),"Baseline recipient made an unauthorized switch.")
        gains = losses = wins = declines = index = 0
        for length in self.lengths:
            delta = 0
            end = index+length
            for i in range(index,end):
                if not after[i]:
                    continue
                if self.labels[i]==2:
                    gains += 1
                    delta += 1
                elif self.labels[i]==1:
                    losses += 1
                    delta -= 1
            wins += delta>0
            declines += delta<0
            index = end
        base = self.labels.count(1)
        return dict(totals=dict(decisions=self.n,base=base,inherited=base+gains-losses,gains=gains,
                    losses=losses,changed=after.count(1),restored=0,revoked=None),
                    by_route=dict(wins=wins,losses=declines,ties=len(self.lengths)-wins-declines),
                    baseline_sha256=sha256(before).hexdigest(),switches_sha256=sha256(after).hexdigest(),
                    restored=False),after

    def revoke(self,trial):
        removed = self.run(self.control)
        require(removed==bytes(self.n) and sha256(removed).hexdigest()==trial["baseline_sha256"],
                "Revocation did not restore all choices.")
        totals = dict(trial["totals"],restored=len(removed),revoked=self.labels.count(1))
        return dict(trial,totals=totals,restored=True,revoked_sha256=sha256(removed).hexdigest()),removed
