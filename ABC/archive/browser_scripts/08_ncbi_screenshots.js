const {chromium}=require('C:/Users/think/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const {capture,out,ledger}=require('./07_database_screenshots');const path=require('path'),fs=require('fs');const root=path.resolve(__dirname,'..');
(async()=>{const c=await chromium.launchPersistentContext(path.join(root,'07_工具','ncbi_browser_profile'),{channel:'chrome',headless:true,viewport:{width:1440,height:1050},args:['--disable-gpu']});const p=c.pages()[0];
await p.goto('https://www.ncbi.nlm.nih.gov/protein/NP_563627.1',{waitUntil:'domcontentloaded',timeout:60000});
await p.getByRole('link',{name:'FASTA',exact:true}).first().waitFor({timeout:30000});
await p.getByRole('heading',{name:'Histone superfamily protein [Arabidopsis thaliana]',exact:true}).scrollIntoViewIfNeeded();await p.mouse.wheel(0,-160);
await capture(p,'08_NCBI记录与下载入口',[[p.getByRole('heading',{name:'Histone superfamily protein [Arabidopsis thaliana]',exact:true}),'① 核对物种与蛋白描述'],[p.getByText('NP_563627.1',{exact:true}),'② 带版本号的登录号'],[p.getByRole('link',{name:'FASTA',exact:true}),'③ 切换FASTA格式'],[p.getByRole('link',{name:'Run BLAST',exact:true}),'④ BLAST检索入口']]);
await p.getByRole('link',{name:'FASTA',exact:true}).first().click();await p.waitForLoadState('domcontentloaded');await p.waitForTimeout(1000);await p.locator('pre').first().scrollIntoViewIfNeeded();await p.mouse.wheel(0,-160);
console.log('FASTA pre',await p.locator('pre').allTextContents());
await capture(p,'09_NCBI真实FASTA序列',[[p.locator('pre').first(),'① 标题行与178 aa蛋白序列'],[p.getByText('Send to:',{exact:true}),'② 导出文件入口']]);
await p.goto('https://www.ncbi.nlm.nih.gov/nuccore/AB088401.1',{waitUntil:'domcontentloaded',timeout:60000});await p.waitForTimeout(1500);
await p.getByRole('link',{name:'FASTA',exact:true}).first().scrollIntoViewIfNeeded();await p.mouse.wheel(0,-120);
await capture(p,'10_NCBI小麦原始克隆',[[p.getByRole('heading',{level:1}),'① 原始克隆，不等于单个卫星单体'],[p.getByText('AB088401.1',{exact:true}),'② 固定序列版本']]);
await p.goto('https://blast.ncbi.nlm.nih.gov/Blast.cgi?PROGRAM=blastn&PAGE_TYPE=BlastSearch&BLAST_SPEC=blast2seq&LINK_LOC=blasttab',{waitUntil:'domcontentloaded',timeout:60000});
await p.locator('textarea[name="QUERY"]').fill('AB099945.1');await p.locator('textarea[name="SUBJECTS"]').fill('AB088401.1');await p.locator('textarea[name="QUERY"]').scrollIntoViewIfNeeded();
await capture(p,'11_BLAST真实查询填写',[[p.locator('textarea[name="QUERY"]'),'① 小麦CS2克隆'],[p.locator('textarea[name="SUBJECTS"]'),'② pBs301原始克隆']]);
console.log('BLAST submit',await p.locator('input[type="submit"]').evaluateAll(xs=>xs.map(x=>({value:x.value,id:x.id}))));
const sb=p.locator('input[type="submit"][value="BLAST"]');if(await sb.count()){await sb.first().click();await p.waitForTimeout(6000);await capture(p,'12_BLAST提交后的任务',[]);for(let i=0;i<20;i++){await p.waitForTimeout(6000);const txt=await p.locator('body').innerText();if(txt.includes('Sequences producing significant alignments')||txt.includes('No significant similarity found')){await capture(p,'13_BLAST真实检索结果',[[p.getByText('Sequences producing significant alignments',{exact:false}),'① 实际命中列表']]);fs.writeFileSync(path.join(out,'NCBI_webBLAST_result_text.txt'),txt);break;}}}
fs.writeFileSync(path.join(out,'NCBI操作记录.json'),JSON.stringify(ledger,null,2));await c.close();console.log('NCBI capture complete');})().catch(e=>{fs.writeFileSync(path.join(out,'NCBI操作记录.json'),JSON.stringify(ledger,null,2));console.error(e);process.exit(1)});
