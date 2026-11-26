'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const {loads}=require('../web/portable-v1.js');
const root=path.join(__dirname,'../fixtures');
const text=fs.readFileSync(path.join(root,'portable_v1.json'),'utf8');
const cases=JSON.parse(fs.readFileSync(path.join(root,'portable_v1_cases.json'),'utf8'));
for(const c of cases){const bytes=Buffer.from(c.replace===null?text:text.replace(c.replace,c.with));if(c.valid)assert.equal(loads(bytes).schema_version,1,c.name);else assert.throws(()=>loads(bytes),undefined,c.name);}
for(const bytes of [Buffer.alloc(5*1024*1024+1),Buffer.from('['.repeat(33)+'0'+']'.repeat(33)),Buffer.from([255]),Buffer.from('{"a":NaN}'),Buffer.from([239,187,191,123,125])])assert.throws(()=>loads(bytes));
console.log(`Portable JavaScript: ${cases.length+5} cases passed`);
