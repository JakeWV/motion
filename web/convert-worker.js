// Pyodide (MPL-2.0) and NumPy (BSD-3-Clause) are served from this site. Nothing is sent anywhere.
import {loadPyodide} from './engine/pyodide.js';
let run;
const boot=(async()=>{
 try{
   postMessage({step:'Loading the converter. The first time takes a little longer…'});
   const py=await loadPyodide({indexURL:new URL('./engine/',import.meta.url).href});
   await py.loadPackage(new URL('./engine/ENGINE_NUMPY',import.meta.url).href,{messageCallback(){}});
   const source=await fetch(new URL('./engine/converter.zip',import.meta.url));
   if(!source.ok)throw new Error('converter files');
   py.unpackArchive(await source.arrayBuffer(),'zip',{extractDir:'/converter'});
   py.runPython('import sys;sys.path.insert(0,"/converter");import web_convert');
   run=py.pyimport('web_convert').run;
   postMessage({ready:true});
 }catch(e){postMessage({fatal:String(e)})}
})();
onmessage=async({data})=>{
 await boot;if(!run)return;
 try{
   const result=run(new Uint8Array(data.buffer),data.name,data.names),[json,bytes]=[result.get(0),result.get(1)];
   const out=bytes.toJs();bytes.destroy();result.destroy();
   postMessage({json,bytes:out},[out.buffer]);
 }catch(e){
   postMessage({json:JSON.stringify({ok:false,error:'This file could not be converted. It may be damaged or too large for this browser.',labels:[],expected:[]}),bytes:new Uint8Array()});
 }
};
