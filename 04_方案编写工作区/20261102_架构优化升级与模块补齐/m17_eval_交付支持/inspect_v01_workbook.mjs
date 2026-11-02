import fs from 'node:fs/promises';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
const root=new URL('.',import.meta.url).pathname.replace(/^\/(\w:)/,'$1');
const p='D:/功能医学agent/01_项目总控/开发交接参考/Codex开发包路线图与验收台账_V0.1.xlsx';
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(p));
console.log((await wb.inspect({kind:'sheet',include:'id,name',range:'A1:H4',maxChars:2500})).ndjson);
const img=await wb.render({sheetName:'阶段路线',range:'A1:H5',scale:1.3,format:'png'});
await fs.writeFile(new URL('v01_preview.png',import.meta.url),new Uint8Array(await img.arrayBuffer()));
