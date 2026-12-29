// Regenerate the small, offline subset of installed design assets.
import {readFileSync, writeFileSync, copyFileSync, mkdirSync} from 'node:fs'
const out = 'web/assets'
mkdirSync(out,{recursive:true})
for(const file of ['three.module.min.js','three.core.min.js'])
  copyFileSync('node_modules/three/build/'+file,out+'/'+file)
copyFileSync('node_modules/three/LICENSE',out+'/three-LICENSE.txt')
for(const family of ['dm-sans','newsreader']){
  const src = 'node_modules/@fontsource-variable/'+family
  copyFileSync(src+'/files/'+family+'-latin-wght-normal.woff2',out+'/'+family+'.woff2')
  copyFileSync(src+'/LICENSE',out+'/'+family+'-LICENSE.txt')
}
const icons = 'box book-open user-round messages-square git-branch waypoints graduation-cap chart-no-axes-column layers layers-3 file-text file-spreadsheet database route truck network circle-help refresh-ccw rotate-ccw chevron-down chevron-right chevron-left arrow-up-right arrow-right arrow-left arrow-down-right arrow-left-right plus minus maximize maximize-2 focus scan map-pin play pause step-forward skip-back timer clock-3 circle-check check circle-alert triangle-alert info flask-conical files upload cloud-upload download activity x ellipsis clipboard-list settings-2 map building-2 warehouse circle-dot briefcase-business lightbulb key-round shield-check door-open eye history list-filter sparkles package open-in-new square-arrow-out-up-right badge-check contact workflow git-fork brain-circuit corner-down-right toggle-left toggle-right panel-right-close circle-dashed notebook-text dot'.split(' ')
const sprite=icons.filter(i=>i!=='open-in-new').map(i=>{
  const svg=readFileSync('node_modules/lucide-static/icons/'+i+'.svg','utf8')
  return '<symbol id="'+i+'" viewBox="0 0 24 24">'+svg.slice(svg.indexOf('>',svg.indexOf('<svg'))+1,svg.indexOf('</svg>'))+'</symbol>'
})
writeFileSync(out+'/icons.svg','<svg xmlns="http://www.w3.org/2000/svg">'+sprite.join('')+'</svg>')
copyFileSync('node_modules/lucide-static/LICENSE',out+'/lucide-LICENSE.txt')
