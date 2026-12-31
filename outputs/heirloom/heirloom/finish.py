"""A small, declarative handover for the last five unrestricted deliveries."""
from itertools import permutations

CAP = 5


def package(answer):
    # The preference answer is the only author input. Never execute model text.
    if answer not in ('finish', 'nearest'):
        raise ValueError('Ask whether to minimize the next drive or the whole finish')
    return dict(schema='heirloom.finish/1', objective=answer, max_stops=CAP,
                time_unit='tenths of a second', return_to_depot=False,
                requires=['matrix', 'no_priority', 'no_windows'], fallback='ask')


def drive(matrix, path):
    return sum(matrix[a][b] for a,b in zip((0,)+path,path))


def nearest(matrix):
    left = set(range(1,len(matrix)))
    path = [0]
    while left:
        node = min(left,key=lambda j:(matrix[path[-1]][j],j))
        path.append(node)
        left.remove(node)
    return tuple(path[1:])


def choose(packet, case):
    """Frozen action contract. Zero denotes the departure, never a destination."""
    if not isinstance(packet,dict) or packet != package(packet.get('objective')):
        raise ValueError('Unsupported skill')
    if not isinstance(case,dict) or set(case) != set(packet['requires']):
        return None
    if case['no_priority'] is not True or case['no_windows'] is not True:
        return None
    m = case['matrix']
    if not isinstance(m,list) or not 3 <= len(m) <= CAP+1:
        return None
    if not all(isinstance(row,list) and len(row)==len(m)
               and all((i>0 and j==0 and v is None) or
                       (type(v) is int and 0 <= v < 2**31)
                       for j,v in enumerate(row)) for i,row in enumerate(m)):
        return None
    if packet['objective']=='nearest':
        return nearest(m)
    return min(permutations(range(1,len(m))),key=lambda p:drive(m,p))
