/* Landau V5: rebuild only after content bundles and app code are final. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const volumes=['sample','vol2','vol3','vol4','vol5','vol6','vol7','vol8'];
const indexes=volumes.map(dir=>dir+'/index.html');
const homeSky=['horizon','neutron','pillars','rings','galaxy','afterglow','moon','comet','binary','lens'].flatMap(p=>[p+'.webp',p+'-mobile.webp']).concat(['charge.webp','globe.webp'],volumes.map((_,i)=>'volume-'+(i+1)+'.webp')).map(p=>'v5/sky/'+p);
const classrooms=['vol1-a','vol1-b','vol1-c','vol2-a','vol2-b','vol2-c','vol3-a','vol3-b','vol3-c','vol4-a','vol4-b','vol4-c','vol5-a','vol5-b','vol5-c','vol6-a','vol6-b','vol6-c','vol7-a','vol7-b','vol7-c','vol8-a','vol8-b','vol8-c'].map(name=>'v5/classrooms/'+name+'.json');
const utilities=['foundation.html','search.html','symbols.html','progress.html','spec.html','notes/manage.html'];
const meta=/<meta name="landau-release" content="[a-f0-9]{12}">\n?/;
const body=/<body\b[^>]*>/i;
const resource=/(<(?:script|link|source|track|img|video)\b[^<>]*?\b(?:srcset|src|href|poster)=")([^"]+)(")/gi;
const theme=/<script data-reader-theme="1" src="\.\.\/assets\/paper\.js(?:\?courses=[a-f0-9]+)?"><\/script>/;
const sharedScene=/(<(?:script|link)\b[^<>]*?\b(?:src|href)="(?:\.\.\/)?(?:v5\/(?:scene-system\.(?:js|css)|observatory\.css)|notes\/notes\.css))(?:\?release=[a-f0-9]{12})?/gi;
const sceneRefs=(html,release='')=>html.replace(sharedScene,(_all,base)=>base+(release?'?release='+release:''));
const volumeBase=/(<link\b[^<>]*?\bhref="assets\/base\.css)(?:\?release=[a-f0-9]{12})?/gi;
const baseRefs=(html,release='')=>html.replace(volumeBase,(_all,base)=>base+(release?'?release='+release:''));
const chapterOrClass=/<div class="toc-ch" id="(ch[0-9]+)"|(<a class="v5-toc-class"[^<>]*?href="\.\.\/index\.html)(?:\?courses=[a-f0-9]{12})?(#[Ll][0-7]-[0-9]{2}\/)ch[0-9]+(?=")/g;
function volumeLinks(html,release=''){
 let chapter='ch1';
 return html.replace(chapterOrClass,(full,heading,prefix,course)=>{
  if(heading){chapter=heading;return full}
  return prefix+(release?'?courses='+release:'')+course+chapter;
 });
}
const symbols='<script src="../assets/symbols.js"></script>';
function sitePath(url){
 const m=url.match(/^(\.?\/)?([a-z0-9._/-]+\.(?:js|css|webp|webm|vtt))(?:\?[^#]*)?$/i);
 return m&&!m[2].split('/').includes('..')?m[2]:null;
}
function hash(value){return createHash('sha256').update(value).digest('hex')}
function generate(read){
 const home=read('index.html').toString(),paths=new Set(['assets/paper.js','assets/symbols.js','assets/symbols.css','v4/catalog.js','v4/courses.js','assets/reader-space.css','assets/aperture-tokens.css','assets/glossary.js','assets/formula-card.js','assets/formula-card.css',...homeSky,...classrooms,'v5/observatory.css','v5/observatory-orbit.svg','v5/spacetime/media/retarded-light.webm','v5/spacetime/media/retarded-light.vtt','v5/spacetime/media/retarded-light-poster.webp',...volumes.map(dir=>dir+'/assets/base.css'),...volumes.map((_,i)=>'v4/scenes/'+(i+1)+'.svg')]);
 const visit=(_all,prefix,url,suffix)=>{
  const p=sitePath(url);if(p)paths.add(p);
  return prefix+(p??url)+suffix;
 };
 const normalized=home.replace(meta,'').replace(resource,visit);
 const hierarchy=indexes.map(p=>[p,volumeLinks(baseRefs(sceneRefs(read(p).toString()))).replace(theme,'').replace(/\r\n/g,'\n').replace(/\n{2,}/g,'\n')]);
 const tools=utilities.map(p=>[p,sceneRefs(read(p).toString().replace(meta,'')).replace(/(data\/search-index\.js|store\.js)(?:\?release=[a-f0-9]{12})?(?=")/g,'$1')]);
 for(const p of ['data/search-index.js','notes/store.js','notes/notes.css'])paths.add(p);
 ['sample/assets/katex.css','v5/finale/titles.woff2','v5/finale/aperture.ogg','v5/finale/aperture.m4a','v5/finale/aperture.webm','v5/finale/horizon.webp','v5/finale/horizon-mobile.webp','v5/finale/moon.webp','v5/finale/moon-mobile.webp'].forEach(p=>paths.add(p));
 const assets=Object.fromEntries([...paths].sort().map(p=>[p,hash(read(p))]));
 const release=hash(JSON.stringify([normalized,hierarchy,tools,assets])).slice(0,12);
 const updated=normalized.replace(resource,(all,prefix,url,suffix)=>{
  const p=sitePath(url);return p?prefix+p+'?release='+release+suffix:all;
 });
 assert.ok(updated.includes('</head>')||body.test(updated),'根入口需要 head 或 body');
 const manifestTag='<meta name="landau-release" content="'+release+'">\n';
 const nextHome=updated.includes('</head>')?updated.replace('</head>',manifestTag+'</head>'):updated.replace(body,tag=>manifestTag+tag);
 const themeTag='<script data-reader-theme="1" src="../assets/paper.js?courses='+release+'"></script>';
 const out={'index.html':nextHome};
 for(const p of indexes){
  const html=read(p).toString();
  assert.ok(html.includes(symbols),p+' 缺少教材目录脚本');
  out[p]=volumeLinks(baseRefs(sceneRefs(theme.test(html)?html.replace(theme,themeTag):html.replace(symbols,themeTag+'\n'+symbols),release),release),release);
 }
 for(const [p,html] of tools){
  out[p]=sceneRefs(html,release).replace(/(data\/search-index\.js|store\.js)(?=")/g,'$1?release='+release).replace('</head>',manifestTag+'</head>');
 }
 out['v5/release.json']=JSON.stringify({format:'landau-v5-release',version:1,release,volumes:indexes,assets},null,2)+'\n';
 return {release,out};
}
function main(){
 const root=path.join(__dirname,'..'),at=p=>path.join(root,p),read=p=>fs.readFileSync(at(p));
 const {release,out}=generate(read),check=process.argv.includes('--check');
 for(const [p,value] of Object.entries(out)){
  if(check)assert.equal(read(p).toString(),value,p+' 版本指纹已过时，请运行 node scripts/v5-release.cjs');
  else {fs.mkdirSync(path.dirname(at(p)),{recursive:true});fs.writeFileSync(at(p),value)}
 }
 console.log('Landau V5 release '+release+' · 八卷目录及根入口一致');
}
if(require.main===module)main();
module.exports={generate};
