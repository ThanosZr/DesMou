'use strict';
// Synthetic DOM contract test, not browser or end-to-end acceptance.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8');
const context=vm.createContext({location:{hash:'#synthetic:el',pathname:'/'},history:{replaceState(){}},document:{},console});
vm.runInContext(source.slice(0,source.indexOf("document.addEventListener('keydown'")),context);
const run=code=>vm.runInContext(code,context);
assert.equal(run("norm('Συνθέσεις')"),'συνθεσεισ');
assert.equal(run("tr('courses')"),'Μαθήματα');
run("lang='en'");assert.equal(run("tr('courses')"),'Courses');
run("render=()=>{};open('home');open('course','synthetic');open('course','synthetic');");
assert.equal(run('groups[0].tabs.length'),3);
assert.equal(run('groups[0].tabs[1].id!==groups[0].tabs[2].id'),true);
run("groups[0].tabs[1].year='2026'");assert.equal(run('groups[0].tabs[2].year'),'');
console.log('6 workspace JS contract assertions passed');
