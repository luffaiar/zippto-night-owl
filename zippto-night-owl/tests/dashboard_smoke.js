// Test the actual offline dashboard JS in a tiny DOM harness, without browser dependencies.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('dashboard.html','utf8');
const data=html.match(/<script type="application\/json" id="data">([\s\S]*?)<\/script>/)[1];
const code=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
const els={data:{textContent:data}};
global.Option=function(label,value){this.label=label;this.value=value};
global.document={getElementById(id){
 if(!els[id])els[id]={value:'',innerHTML:'',style:{},options:[],add(o){if(!this.options.length)this.value=o.value;this.options.push(o)}};
 return els[id]
}};
vm.runInThisContext(code);
assert(els.kpis.innerHTML.includes('1,73,726'));
els.city.value='Hyderabad';els.band.value='Night';els.week.value='Since launch';els.group.value='All groups';els.group.onchange();assert(els.kpis.innerHTML.includes('5,061'));assert(els.kpis.innerHTML.includes('52.14'));
els.week.value='Week 1';els.week.onchange();assert(els.weekChart.innerHTML.includes('No matching orders'));
console.log('PASS: offline dashboard default, filtered city/night, and empty prelaunch night views.');
