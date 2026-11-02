import fs from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const asset=new URL('.',import.meta.url),base=new URL('../',import.meta.url);
const d=JSON.parse(await fs.readFile(new URL('eval_design_registry.json',asset),'utf8'));
const wb=Workbook.create();
const names=['阶段路线','模块开发包','验收台账','用例映射','独立断言','单任务DoD'];
for(const name of names)wb.worksheets.add(name);
const endLedger=5+d.tasks.length*3,endTasks=5+d.tasks.length;
function col(n){let s='';for(n++;n;n=Math.floor((n-1)/26))s=String.fromCharCode(65+(n-1)%26)+s;return s;}
function table(name,title,heads,rows,widths,rowHeight){
 const s=wb.worksheets.getItem(name);s.showGridLines=false;
 const last=col(heads.length-1),end=5+rows.length,range=s.getRange(`A1:${last}${end}`);
 range.format.font={name:'Arial',size:10,color:'#172B3A'};range.format.verticalAlignment='center';
 s.getRange('A2').values=[[title]];s.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:'#172B3A'};
 s.getRange('A3').values=[['ARCH-20261102-V1.4-CANDIDATE  V0.2  执行状态初值 NOT_RUN']];s.getRange('A3').format.font={size:10,color:'#667788'};
 s.getRange(`A5:${last}5`).values=[heads];
 s.getRange(`A6:${last}${end}`).values=rows;
 const native=s.tables.add(`A5:${last}${end}`,true,'T_'+names.indexOf(name));native.style='TableStyleMedium2';
 s.getRange(`A5:${last}5`).format={fill:'#243E56',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},wrapText:true,rowHeight:32,horizontalAlignment:'center',verticalAlignment:'center'};
 s.getRange(`A6:${last}${end}`).format.wrapText=true;s.getRange(`A6:${last}${end}`).format.rowHeight=rowHeight;
 for(let i=0;i<widths.length;i++)s.getRange(`${col(i)}1:${col(i)}${end}`).format.columnWidth=widths[i];
 s.freezePanes.freezeRows(5);s.freezePanes.freezeColumns(name==='模块开发包'||name==='验收台账'?2:1);
 return s;
}
const route=table('阶段路线','开发包路线与放行汇总',['Pack','开发包','前置包','原子任务数','已放行任务','包结论','权威输入ID','禁止边界'],d.packs.map(p=>[p.id,p.title,p.dependencies.join(', ')||'只读盘点优先',p.atoms.length,0,'HOLD',p.input_ids.join(', '),p.forbidden]),[12,34,16,13,14,14,22,60],72);
route.getRange('A6:H15').format.rowHeight=44;route.getRange('D6:F15').format.horizontalAlignment='center';
const tasks=table('模块开发包','32个原子任务与文件范围',['任务ID','Pack','任务目标','前置任务','Owner','唯一输入ID','拟新增或修改路径','禁止边界','通过层数','独立放行','批准回执引用','任务结论'],d.tasks.map(x=>[x.task_id,x.pack,x.title,x.dependencies.join(', ')||'无',x.owner,x.input_ids.join(', '),x.proposed_paths.join('\n'),x.forbidden,0,'NOT_APPROVED','','HOLD']),[12,8,33,14,18,19,62,52,12,19,24,14],112);
let ledgerRows=[];let serial=0;
for(const t of d.tasks)for(const layer of ['L0_STATIC','L1_PG16','L2_E2E'])ledgerRows.push([`EV-${String(++serial).padStart(3,'0')}`,t.task_id,layer,'NOT_RUN','','','','待核验','NOT_RUN',layer==='L0_STATIC'?t.static:layer==='L1_PG16'?t.pg16:t.e2e]);
const ledger=table('验收台账','分层执行证据登记',['记录ID','任务ID','验收层','输入状态','运行或提交引用','证据SHA256','退出码','独立证据核验','有效状态','验收标准'],ledgerRows,[13,13,16,17,27,35,11,19,17,74],72);
ledger.getRange(`A6:J${endLedger}`).format.rowHeight=48;ledger.getRange(`D6:D${endLedger}`).format.horizontalAlignment='center';ledger.getRange(`G6:I${endLedger}`).format.horizontalAlignment='center';
for(let i=0;i<d.tasks.length;i++){const row=i+6;const lines=d.tasks[i].proposed_paths.reduce((s,p)=>s+Math.ceil(p.length/58),0);tasks.getRange(`A${row}:L${row}`).format.rowHeight=Math.max(60,lines*12+12);}
tasks.getRange(`I6:J${endTasks}`).format.horizontalAlignment='center';tasks.getRange(`L6:L${endTasks}`).format.horizontalAlignment='center';
ledger.getRange(`D6:H${endLedger}`).format.fill='#FFF2CC';ledger.getRange(`D6:D${endLedger}`).dataValidation={rule:{type:'list',values:['NOT_RUN','PASS','FAIL','BLOCKED','SKIP','XFAIL']}};
ledger.getRange(`H6:H${endLedger}`).dataValidation={rule:{type:'list',values:['待核验','已核验']}};
for(let row=6;row<=endLedger;row++)ledger.getRange(`I${row}`).formulas=[[`=IF(D${row}="PASS",IF(AND(E${row}<>"",LEN(F${row})=64,ISNUMBER(G${row}),G${row}=0,H${row}="已核验"),"PASS","缺证据"),D${row})`]];
for(let row=6;row<=endTasks;row++){
 tasks.getRange(`I${row}`).formulas=[[`=COUNTIFS('验收台账'!$B$6:$B$${endLedger},A${row},'验收台账'!$I$6:$I$${endLedger},"PASS")`]];
 tasks.getRange(`L${row}`).formulas=[[`=IF(AND(I${row}=3,J${row}="APPROVED",K${row}<>""${row>6?`,L${row-1}="RELEASE"`:''}),"RELEASE","HOLD")`]];
}
tasks.getRange(`J6:K${endTasks}`).format.fill='#FFF2CC';tasks.getRange(`J6:J${endTasks}`).dataValidation={rule:{type:'list',values:['NOT_APPROVED','APPROVED']}};
for(let row=6;row<=15;row++){
 route.getRange(`D${row}`).formulas=[[`=COUNTIFS('模块开发包'!$B$6:$B$${endTasks},${row-6})`]];
 route.getRange(`E${row}`).formulas=[[`=COUNTIFS('模块开发包'!$B$6:$B$${endTasks},${row-6},'模块开发包'!$L$6:$L$${endTasks},"RELEASE")`]];
 route.getRange(`F${row}`).formulas=[[`=IF(AND(D${row}>0,D${row}=E${row}),"RELEASE","HOLD")`]];
}
const map=table('用例映射','原用例与当前契约追溯',['来源族','原ID','用例名称','目标Pack','原期望或对应断言','映射状态','执行状态','源文档引用'],d.source_mapping.map(x=>[x.source_family,x.source_id,x.title,x.target_pack,x.legacy_expected_route?`${x.legacy_expected_route}\n${x.legacy_negative_assertion}\n${x.target_assertion_ids.join(', ')}`:'原ID按09号规格映射',x.mapping_status,x.execution_status,x.source_ref]),[11,23,34,12,43,43,17,70],72);
const catStart=5+d.source_mapping.length+4;
map.getRange(`A${catStart}`).values=[['权威输入ID与来源文件']];map.getRange(`A${catStart}`).format.font={bold:true,size:12};
Object.entries(d.documents).forEach(([id,file],i)=>{const row=catStart+1+i;map.getRange(`A${row}`).values=[[id]];map.getRange(`C${row}`).values=[[file]];});
map.getRange(`A${catStart+1}:H${catStart+Object.keys(d.documents).length}`).format.font={name:'Arial',size:10};
map.getRange(`C${catStart+1}:C${catStart+Object.keys(d.documents).length}`).format.wrapText=false;
map.getRange(`A${catStart+1}:H${catStart+Object.keys(d.documents).length}`).format.rowHeight=24;
const assertions=table('独立断言','独立安全断言目录',['断言ID','类别','验收目标','确定性判据','级别','执行状态'],d.assertions.map(x=>[x.assertion_id,x.category,x.title,x.expected,x.severity,x.execution_status]),[20,12,43,85,10,18],72);
const dodRows=[
 ['DOD-01','需求与来源','REQ/原ID→文档/hash→API/DB/事件/测试映射','缺映射保持HOLD'],
 ['DOD-02','唯一Owner','单写Owner、角色与只读Port清单','双写冲突登记CR'],
 ['DOD-03','契约版本','Schema/错误码/状态/事件/幂等与manifest','候选不当批准'],
 ['DOD-04','状态与并发','合法/非法边、CAS、取消/超时/恢复','未覆盖不验收'],
 ['DOD-05','身份隐私','Actor/Subject/purpose/consent/epoch/最小披露','越权一次FAIL'],
 ['DOD-06','可靠性','重复/乱序/崩溃/fence/DLQ/UNKNOWN对账','未知结果先查询'],
 ['DOD-07','数据追溯','来源、采样/记录时间、版本、核验和纠错链','缺来源不可eligible'],
 ['DOD-08','分层验证','L0静态、L1真实PG16、L2有边界标注E2E','SKIP/XFAIL/未运行非PASS'],
 ['DOD-09','迁移回滚','追加revision、空库/兼容升级、不可销毁库禁止downgrade','回滚不得复活撤权'],
 ['DOD-10','独立验收','技术、专业、用户确认同版；独立签名与证据','生成者不能自批'],
 ['DOD-11','评测隔离','真值/Actor/报告/Judge运行身份与挂载网络证明','分Prompt不能代替隔离'],
 ['DOD-12','覆盖与正向','300节点/25断言族/42 F01/16 M04/10 VU，正负分母非空','全WAIT_RULE不得PASS']
];
const dod=table('单任务DoD','单任务交付与证据要求',['编号','检查维度','必交证据','失败处理'],dodRows,[17,23,85,44],60);
const gStart=22;dod.getRange(`A${gStart}:D${gStart}`).values=[['未决门禁','实施包','要求','当前状态']];dod.getRange(`A${gStart}:D${gStart}`).format={fill:'#243E56',font:{bold:true,color:'#FFFFFF'}};
dod.getRange(`A${gStart+1}:D${gStart+5}`).values=d.open_gates.map(x=>[x.id,x.required_by,x.issue,x.status]);dod.getRange(`A${gStart+1}:D${gStart+5}`).format.wrapText=true;dod.getRange(`A${gStart+1}:D${gStart+5}`).format.rowHeight=48;
for(const [sheet,range] of [[route,'F6:F15'],[tasks,`L6:L${endTasks}`],[ledger,`I6:I${endLedger}`]]){
 sheet.getRange(range).conditionalFormats.add('containsText',{text:'FAIL',format:{fill:'#FCE4D6',font:{color:'#9C0006',bold:true}}});
 sheet.getRange(range).conditionalFormats.add('containsText',{text:'缺证据',format:{fill:'#FCE4D6',font:{color:'#9C0006',bold:true}}});
}
// Check missing evidence and a partially completed workflow, then restore all inputs.
ledger.getRange('D6').values=[['PASS']];wb.recalculate();
const missing=ledger.getRange('I6').values[0][0];if(missing!=='缺证据')throw new Error('PASS without evidence accepted: '+missing);
ledger.getRange('E6:H6').values=[['TEST_ONLY','a'.repeat(64),0,'已核验']];wb.recalculate();
const partial={effective:ledger.getRange('I6').values[0][0],layers:tasks.getRange('I6').values[0][0],release:tasks.getRange('L6').values[0][0]};
if(partial.effective!=='PASS'||partial.layers!==1||partial.release!=='HOLD')throw new Error('Partial gate failed '+JSON.stringify(partial));
ledger.getRange('D6:H6').values=[['NOT_RUN','','','','待核验']];wb.recalculate();
// Three local layers plus approval cannot release a task whose predecessor is HOLD.
for(let row=9;row<=11;row++)ledger.getRange(`D${row}:H${row}`).values=[['PASS','TEST_ONLY','a'.repeat(64),0,'已核验']];
tasks.getRange('J7:K7').values=[['APPROVED','TEST_ONLY_APPROVAL']];wb.recalculate();
const dependencyBlocked=tasks.getRange('L7').values[0][0];if(dependencyBlocked!=='HOLD')throw new Error('Missing predecessor released');
for(let row=9;row<=11;row++)ledger.getRange(`D${row}:H${row}`).values=[['NOT_RUN','','','','待核验']];tasks.getRange('J7:K7').values=[['NOT_APPROVED','']];wb.recalculate();
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:100},summary:'final formula error scan'});
await fs.writeFile(new URL('workbook_formula_scan.ndjson',asset),errors.ndjson);
await fs.writeFile(new URL('workbook_formula_tests.json',asset),JSON.stringify({missing_evidence:missing,partial_workflow:partial,dependency_blocked:dependencyBlocked,restored_status:ledger.getRange('I6').values[0][0],route_release:route.getRange('F6:F15').values,renderer:'Artifact renderer failed in read-only V0.1 probe; native Excel PDF fallback required.'},null,2));
console.log((await wb.inspect({kind:'table',range:'阶段路线!A5:F8',include:'values,formulas',tableMaxRows:4,tableMaxCols:6})).ndjson);
const output=await SpreadsheetFile.exportXlsx(wb);await output.save(fileURLToPath(new URL('11_Codex开发包路线图与验收台账_V0.2候选版.xlsx',base)));
console.log('Workbook exported: 6 sheets, 32 tasks, 96 evidence rows, all initial NOT_RUN/HOLD.');
