// A visible isolated browser for user-assisted verification. Never bypass CAPTCHA.
const {chromium}=require('C:/Users/think/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path');const root=path.resolve(__dirname,'..');
(async()=>{
 const c=await chromium.launchPersistentContext(path.join(root,'07_工具','ncbi_browser_profile'),{channel:'chrome',headless:false,viewport:{width:1440,height:1050},args:['--disable-gpu']});
 const p=c.pages()[0]||await c.newPage();await p.goto('https://www.ncbi.nlm.nih.gov/protein/NP_563627.1',{waitUntil:'domcontentloaded',timeout:60000});
 console.log('User verification window opened:',await p.title());
 for(let i=0;i<90;i++){
  await p.waitForTimeout(10000);
  const title=await p.title(); const text=(await p.locator('body').innerText()).slice(0,4000);
  if(title.includes('Histone')||text.includes('RefSeq: NP_563627.1')){
   const out=path.join(root,'04_科研图','数据库实操');fs.mkdirSync(out,{recursive:true});
   await p.screenshot({path:path.join(out,'NCBI_record_raw.png')});
   fs.writeFileSync(path.join(out,'NCBI_assisted_capture.json'),JSON.stringify({url:p.url(),title,utc:new Date().toISOString(),method:'Real browser; user-assisted verification if requested'},null,2));
   console.log('Verified official record captured');break;
  }
 }
 await c.close();
})().catch(e=>{console.error(e);process.exit(1)});
