const { chromium } = require('playwright'); const path=require('path');
(async()=>{const b=await chromium.launch();for(const [h,n] of [['','V3_11_login'],['#error','V3_11b_login_error'],['#lock','V3_11c_login_lockout']]){
 const p=await (await b.newContext({viewport:{width:1440,height:900}})).newPage();await p.goto('file://'+path.join(__dirname,'html/V3_11_login.html')+h);await p.waitForTimeout(h?1500:4800);await p.screenshot({path:path.join(__dirname,'png',n+'.png')});}
 await b.close()})();
