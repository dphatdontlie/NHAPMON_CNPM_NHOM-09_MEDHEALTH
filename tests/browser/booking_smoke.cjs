const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const path = require('node:path');
const os = require('node:os');

(async () => {
  const repo = path.resolve(__dirname, '../..');
  const python = process.env.MEDHEALTH_TEST_PYTHON || path.join(repo, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
  const server = spawn(python, ['-X', 'utf8', path.join(__dirname, 'booking_server.py')], {cwd: repo});
  let browser;
  try {
    const ready = await new Promise((resolve, reject) => {
      let data = '';
      const timeout = setTimeout(() => reject(new Error('Test server startup timeout')), 15000);
      server.stdout.on('data', chunk => {
        data += chunk;
        if (data.includes('\n')) { clearTimeout(timeout); resolve(JSON.parse(data.split('\n')[0])); }
      });
      server.once('error', reject);
      server.once('exit', code => { if (!data) reject(new Error('Server exited: ' + code)); });
    });
    const base = `http://127.0.0.1:${ready.port}`;
    browser = await chromium.launch({channel:'msedge',headless:true});
    const context = await browser.newContext({viewport:{width:1280,height:900}});
    await context.addCookies([{name:'booking_test_user',value:'1',url:base}]);
    const page = await context.newPage();
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/static/js/auth.js', route=>route.fulfill({contentType:'text/javascript',body:`
      window.__bookingTestUser = {id:1,full_name:'Browser A'};
      export async function initAuth() {}
      export function getCurrentUser(){ return window.__bookingTestUser; }
      export async function apiFetch(path,options={}){
        const response=await fetch('/api/v1'+path,{...options,credentials:'same-origin',headers:{'Content-Type':'application/json','X-Test-CSRF':'browser-test',...(options.headers||{})}});
        const body=await response.json();
        if(!response.ok)throw Object.assign(new Error(body.error.message),body.error,{status:response.status});
        return body.data;
      }
    `}));
    await page.goto(base,{waitUntil:'networkidle'});
    await page.locator('#appointments-root').getByText('Chưa có lịch hẹn trên trang này.').waitFor();
    let requests=[];
    let dropResponse=true;
    await page.route('**/api/v1/appointments',async route=>{
      requests.push(route.request().headers()['idempotency-key']);
      if(dropResponse){dropResponse=false;await route.fetch();await route.abort('failed');}
      else await route.continue();
    });
    const select = () => page.evaluate(({slot,doctor})=>window.dispatchEvent(new CustomEvent('medhealth:slot-selected',{detail:{slot,doctor}})),ready);
    const hostile='<img src=x onerror="window.__xss=true">';
    await select();
    await page.getByLabel('Lý do khám (1–500 ký tự)').fill(hostile);
    await page.getByRole('button',{name:'Xác nhận đặt lịch',exact:true}).click();
    await page.locator('#booking-root [role="alert"]').waitFor();
    await page.getByRole('button',{name:'Xác nhận đặt lịch',exact:true}).click();
    await page.locator('#booking-root').getByText(/Đã ghi nhận lịch/).waitFor();
    await page.locator('#appointments-root article').waitFor();
    assert.equal(requests.length,2);
    assert.equal(requests[0],requests[1]);
    const mineResponse=await context.request.get(base+'/api/v1/appointments/mine');
    const mine=(await mineResponse.json()).data;
    assert.equal(mine.total,1);
    const id=mine.items[0].id;
    const oldCode=mine.items[0].code;
    assert.equal(await page.locator('#appointments-root img').count(),0);
    assert.equal(await page.evaluate(()=>window.__xss),undefined);
    assert((await page.locator('#appointments-root').textContent()).includes(hostile));
    await page.reload({waitUntil:'networkidle'});
    await page.locator('#appointments-root').getByText('Mã lịch: '+oldCode).waitFor();
    await page.getByRole('button',{name:'Hủy lịch',exact:true}).click();
    await page.getByRole('button',{name:'Giữ lịch',exact:true}).click();
    assert.equal(await page.getByRole('button',{name:'Xác nhận hủy lịch',exact:true}).count(),0);
    await page.getByRole('button',{name:'Hủy lịch',exact:true}).click();
    await page.getByRole('button',{name:'Xác nhận hủy lịch',exact:true}).click();
    await page.locator('#appointments-root').getByText('Trạng thái: Đã hủy').waitFor();
    await select();
    await page.getByLabel('Lý do khám (1–500 ký tự)').fill('New intent after cancellation');
    await page.getByRole('button',{name:'Xác nhận đặt lịch',exact:true}).click();
    await page.locator('#appointments-root').getByText('Trạng thái: Chờ xác nhận').waitFor();
    assert.notEqual(requests[2],requests[0]);
    for(const width of [1280,390]){
      await page.setViewportSize({width,height:900});
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
      await page.screenshot({path:path.join(os.tmpdir(), `medhealth-booking-ui-${width}.png`),fullPage:true});
    }
    let releaseOld;
    let oldReady;
    const oldHeld=new Promise(resolve=>{oldReady=resolve;});
    const hold=new Promise(resolve=>{releaseOld=resolve;});
    let held=false;
    await page.route('**/api/v1/appointments/mine?*',async route=>{
      if(!held){held=true;const result=await route.fetch();oldReady();await hold;await route.fulfill({response:result});}
      else await route.continue();
    });
    await page.evaluate(()=>window.dispatchEvent(new CustomEvent('medhealth:appointments-changed',{detail:{slot_id:1}})));
    await oldHeld;
    await context.addCookies([{name:'booking_test_user',value:'2',url:base}]);
    await page.evaluate(()=>{
      window.__bookingTestUser={id:2,full_name:'Browser B'};
      window.dispatchEvent(new CustomEvent('medhealth:auth-changed',{detail:{user:window.__bookingTestUser}}));
    });
    await page.locator('#appointments-root').getByText('Chưa có lịch hẹn trên trang này.').waitFor();
    const oldDelivered=page.waitForResponse(response=>response.url().includes('/appointments/mine?'));
    releaseOld();
    await oldDelivered;
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    assert(!(await page.locator('#appointments-root').textContent()).includes(oldCode));
    assert((await page.locator('#appointments-root').textContent()).includes('Chưa có lịch hẹn'));
    const denied=await context.request.post(base+`/api/v1/appointments/${id}/cancel`,{headers:{'X-Test-CSRF':'browser-test'}});
    assert.equal(denied.status(),404);
    await page.evaluate(()=>window.dispatchEvent(new CustomEvent('medhealth:auth-changed',{detail:{user:null}})));
    assert((await page.locator('#appointments-root').textContent()).includes('Đăng nhập'));
    assert.equal(errors.length,0);
    console.log(JSON.stringify({browser:'Edge headless',database:'temporary real SQLite',auth:'test adapter only',lostResponseRetry:'PASS',sameRequestKey:'PASS',textSafety:'PASS',reload:'PASS',cancelAndRebook:'PASS',newKeyForNewIntent:'PASS',accountSwitchLateResponse:'PASS',ownerDenied:'PASS',desktopAndMobile:'PASS',logoutClear:'PASS',pageErrors:errors}));
  } finally {
    if(browser)await browser.close();
    server.kill();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
