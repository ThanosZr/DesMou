'use strict';
// Disposable local page only. Keep the real viewer, annotations, URL lifecycle
// and image decoder. Intercept the raster, never change the shipped viewer.
const {chromium}=require('playwright');
const fs=require('node:fs'),cp=require('node:child_process'),assert=require('node:assert/strict');
const {origin,secret,arm,stride,routing,idleMs,dispose,hold,...material}=JSON.parse(fs.readFileSync(0,'utf8'));

function mountProbe({arm,material}){
    const panel=document.createElement('section');
    panel.className='study-pdf';
    panel.style.cssText='position:fixed;inset:30px;background:white;overflow:auto;z-index:3000';
    document.body.append(panel);
    const raw=Uint8Array.from(atob(material.png),c=>c.charCodeAt(0)),request=window.fetch;
    const counters={checks:0,loads:0,draws:0,clears:0,over20ms:0,elapsedMs:0,textRequests:0,textErrors:0};
    let extra=async()=>{};
    if(material.body)Object.assign(counters,{ok:0,wire:0,bodies:0});
    window.fetch=async (url,...args)=>{
        if(url==='/api/pdf-text'){
            counters.textRequests++;
            if(material.body){
                const fetchText=async(network,read,failed=false)=>{
                    if(network)counters.wire++;
                    const response=network?await request.call(window,url,...args):new Response(material.body);
                    if(response.status!==(failed?404:200))throw Error('unexpected text status');
                    if(failed)counters.textErrors++;else counters.ok++;
                    if(read){
                        const body=await response.text();
                        if(body!==material.body)throw Error('text mismatch');
                        counters.bodies++;
                    }
                    return response;
                };
                const result=await fetchText(true,false);
                // The viewer consumes the first response itself. All further
                // work is independent of its page cache and text layer.
                const read=result.json.bind(result);
                result.json=async()=>{
                    const value=await read();
                    if(JSON.stringify(value)!==material.body)throw Error('unexpected viewer text');
                    counters.bodies++;
                    return value;
                };
                if(arm!=='reuse')extra=()=>fetchText(arm!=='replay',!arm.startsWith('headers'),arm.endsWith('404'));
                return result;
            }
            if(arm==='cached')return Response.json({page:1,text:'',boxes:[]});
            const result=await request.call(window,url,...args);
            if(!result.ok)counters.textErrors++;
            return result;
        }
        if(url!=='/api/pdf-preview')return request.call(window,url,...args);
        const response=new Response(raw,{headers:{'X-DesMou-Page':'1','X-DesMou-Pages':'5','Content-Type':'image/png'}});
        const read=response.blob.bind(response);
        response.blob=async()=>{
            const blob=await read();
            if(await studyDigest('SHA-256',await blob.arrayBuffer())!==material.digest)throw Error('wrong raster');
            counters.checks++;
            return blob;
        };
        return response;
    };
    const mount=window.ptMount;
    const originalCreate=URL.createObjectURL,originalRevoke=URL.revokeObjectURL;
    window.ptMount=(...args)=>{
        const tools=mount(...args),{draw,clear}=tools;
        tools.draw=()=>{
            counters.draws++;
            if(arm!=='neither'&&arm!=='clear')return draw.call(tools);
        };
        tools.clear=()=>{
            counters.clears++;
            if(arm!=='neither'&&arm!=='draw')return clear.call(tools);
        };
        return tools;
    };
    const create=URL.createObjectURL.bind(URL),revoke=URL.revokeObjectURL.bind(URL),live=new Set();
    URL.createObjectURL=blob=>{const url=create(blob);live.add(url);return url;};
    URL.revokeObjectURL=url=>{live.delete(url);revoke(url);};
    let ready=()=>{};
    pdfPanel(panel,{ref:{file:material.file,name:'Probe.pdf'},page:1,zoom:90,kind:'document'},()=>{
        if(panel.dataset.pdfReady){counters.loads++;ready();}
    });
    const retry=panel.querySelector('[data-pdf=retry]');
    window.redrawProbe={panel,dispose:()=>{
        panel.cleanup();panel.remove();
        window.ptMount=mount;window.fetch=request;
        URL.createObjectURL=originalCreate;URL.revokeObjectURL=originalRevoke;
        // Drop the panel, the retry handler and the injected fetch closures.
        // Retain plain counters only, independent of the disposed DOM.
        const end={...counters,urls:live.size,mounted:panel.isConnected};
        delete window.redrawProbe;
        return end;
    },stats:()=>({...counters,urls:live.size,mounted:panel.isConnected,
        hasText:panel.querySelector('.pt-text')?.textContent.includes('DesMou')}),lap:async count=>{
        const start=performance.now();
        for(let i=0;i<count;i++){
            const done=new Promise(resolve=>{ready=resolve;});
            const at=performance.now();
            retry.click();
            await done;
            if(material.body)await extra();
            const left=20-(performance.now()-at);
            if(left>0)await new Promise(resolve=>setTimeout(resolve,left));
            else counters.over20ms++;
        }
        counters.elapsedMs+=performance.now()-start;
    }};
}

async function memory(browserSession){
    const {processInfo}=await browserSession.send('SystemInfo.getProcessInfo');
    const roles=['browser','renderer','GPU'];
    const ids=processInfo.filter(row=>roles.includes(row.type));
    const query='Get-Process -Id ([int[]]($env:DESMOU_SAMPLE_IDS -split ",")) -ErrorAction Stop | Select-Object Id,PrivateMemorySize64 | ConvertTo-Json -Compress';
    const values=JSON.parse(cp.execFileSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',query],{
        windowsHide:true,encoding:'utf8',env:{...process.env,DESMOU_SAMPLE_IDS:ids.map(x=>x.id).join(',')}
    }));
    const result={processes:{}};
    for(const role of roles){
        const group=ids.filter(row=>row.type===role);
        assert(group.length>0);
        result.processes[role]=group.length;
        result[role]=group.reduce((sum,row)=>sum+values.find(v=>v.Id===row.id).PrivateMemorySize64/1024,0);
    }
    return result;
}

let phase='launch',completed=0;
async function run(){
    // Keep isolation independent of Playwright routing. Chrome may connect
    // directly only to this server. A local proxy rejects every other target.
    assert.match(origin,/^http:\/\/127\.0\.0\.1:\d+$/);
    const deny=require('node:http').createServer((req,res)=>{res.writeHead(403);res.end();});
    deny.on('connect',(_,socket)=>socket.destroy());
    await new Promise(resolve=>deny.listen(0,'127.0.0.1',resolve));
    deny.unref();
    const browser=await chromium.launch({channel:'chrome',headless:true,args:[
        '--proxy-server=http://127.0.0.1:'+deny.address().port,
        '--proxy-bypass-list=<-loopback>;'+origin,'--disable-quic'
    ]});
    try{
        const ctx=await browser.newContext({viewport:{width:1280,height:890},reducedMotion:'reduce',serviceWorkers:'block'});
        const page=await ctx.newPage(),rows=[];
        let errors=0,foreign=0,observed=0,intercepted=0,missedBlocks=0;
        const endpoint=origin+'/api/pdf-text',blockMs=240*stride;
        ctx.on('request',req=>{
            const url=req.url();
            if(!url.startsWith(origin+'/')&&!url.startsWith('blob:'+origin+'/')&&!url.startsWith('data:'))foreign++;
            if(req.url()===endpoint)observed++;
        });
        page.on('pageerror',()=>errors++);
        if(routing!=='direct')await ctx.route('**/*',route=>{
            if(route.request().url()===endpoint)intercepted++;
            return route.request().url().startsWith(origin+'/')?route.continue():route.abort();
        });
        const cdp=await ctx.newCDPSession(page),system=await browser.newBrowserCDPSession();
        if(routing)await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});
        phase='startup';
        await page.goto(origin+'/#'+secret+':en');
        await page.waitForFunction(()=>settingsLoaded&&connected&&!!data?.snapshot,null,{timeout:15000});
        phase='mount';
        await page.evaluate(mountProbe,{arm,material});
        await page.waitForFunction(()=>redrawProbe.panel.dataset.pdfReady==='1:90',null,{timeout:7000});
        if(material.body)await page.waitForFunction(()=>redrawProbe.stats().hasText,null,{timeout:7000});
        for(let i=0;i<=5;i++){
            phase='work';
            if(i){
                const start=performance.now();
                await page.evaluate(n=>redrawProbe.lap(n),8*stride);
                if(routing){
                    const left=blockMs-(performance.now()-start);
                    if(left>0)await page.waitForTimeout(left);else missedBlocks++;
                }
            }
            phase='sample';
            await cdp.send('HeapProfiler.collectGarbage');
            await cdp.send('Memory.simulatePressureNotification',{level:'critical'});
            await page.waitForTimeout(500);
            await cdp.send('HeapProfiler.collectGarbage');
            rows.push({cycle:i*stride,version:browser.version(),
                ...(routing?{routing,observed,intercepted,blockMs,missedBlocks}:{}),...await memory(system),
                ...await page.evaluate(()=>redrawProbe.stats()),...await cdp.send('Memory.getDOMCounters')});
            completed++;
        }
        if(idleMs){
            phase='idle';
            const start=performance.now();
            await page.waitForTimeout(idleMs);
            const sample=await memory(system);
            rows.push({idleMs:performance.now()-start,observed,intercepted,...sample,
                ...await page.evaluate(()=>redrawProbe.stats())});
        }
        if(hold){
            assert(idleMs>0&&!dispose);
            phase='held';
            const start=performance.now();
            await page.waitForTimeout(idleMs);
            const sample=await memory(system);
            rows.push({idleMs:performance.now()-start,observed,intercepted,...sample,
                ...await page.evaluate(()=>redrawProbe.stats())});
        }
        phase='cleanup';
        const end=await page.evaluate(()=>redrawProbe.dispose());
        assert.equal(end.urls,0);
        assert.equal(end.mounted,false);
        if(dispose){
            phase='disposed';
            const start=performance.now();
            await page.waitForTimeout(idleMs);
            const sample=await memory(system);
            rows.push({idleMs:performance.now()-start,observed,intercepted,...sample,...end});
        }
        phase='page-errors';
        assert.equal(errors,0);
        phase='foreign-requests';
        assert.equal(foreign,0);
        console.log(JSON.stringify(rows));
    }finally{await browser.close();deny.close();}
}
// Do not log exceptions that might contain the local launch URL.
run().catch(error=>{
    const reason=['unexpected text status','text mismatch','wrong raster','Failed to fetch','Target closed','AbortError','Timeout','context was destroyed','InvalidStateError'].find(s=>error.message?.includes(s))||'other';
    console.error('Redraw probe failed. Exclude this arm.',JSON.stringify({phase,completed,reason}));
    process.exitCode=1;
});
