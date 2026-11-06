"""Build the reviewable M08 engineering specification and its Markdown source."""
from pathlib import Path
import json, re
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT

B=Path(__file__).resolve().parent
SS=B.parents[1]/'00_权威合同_SingleSource'
seed=json.loads((SS/'m08_synthetic_seed_rules.json').read_text(encoding='utf-8'))
D=Document();sec=D.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.left_margin=sec.right_margin=Cm(2)
sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.7)
for name,size in [('Normal',10),('Title',20),('Heading 1',14),('Heading 2',11.5)]:
    sty=D.styles[name];sty.font.name='Microsoft YaHei';sty.font.size=Pt(size);sty.font.color.rgb=RGBColor(0,0,0)
    sty._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'Microsoft YaHei')
    sty.paragraph_format.space_after=Pt(6);sty.paragraph_format.line_spacing=1.15
    if name!='Normal':sty.font.bold=True;sty.paragraph_format.keep_with_next=True
for border in list(D.styles.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
foot=sec.footer.paragraphs[0];foot.alignment=2
r=foot.add_run('M08 V1.0候选版  S1未审批  |  ');r.font.size=Pt(8)
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');foot._p.append(fld)
md=[]
def p(text):
    para=D.add_paragraph(text);para.paragraph_format.widow_control=True
    md.append(text+'\n')
def h(text,level=1):D.add_heading(text,level=level);md.append('#'*(level+1)+' '+text+'\n')
def page(title):
    para=D.add_heading(title,level=1);para.paragraph_format.page_break_before=True
    md.append('<!-- PAGEBREAK -->\n');md.append('## '+title+'\n')
def table(headers,rows,widths=None):
    widths=widths or [17/len(headers)]*len(headers)
    t=D.add_table(rows=1,cols=len(headers));t.autofit=False
    for c,w in zip(t.columns,widths):c.width=Cm(w)
    borders=OxmlElement('w:tblBorders')
    for edge in ['top','left','bottom','right','insideH','insideV']:
        el=OxmlElement('w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');borders.append(el)
    t._tbl.tblPr.append(borders)
    for ri,values in enumerate([headers]+list(rows)):
        row=t.rows[0] if ri==0 else t.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        if ri==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for i,value in enumerate(values):
            cell=row.cells[i];cell.width=Cm(widths[i]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            pr=cell._tc.get_or_add_tcPr();shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'DCE6F1' if ri==0 else 'F5F7FA' if ri%2==0 else 'FFFFFF');pr.append(shade)
            margins=OxmlElement('w:tcMar')
            for side in ['top','left','bottom','right']:
                e=OxmlElement('w:'+side);e.set(qn('w:w'),'65');e.set(qn('w:type'),'dxa');margins.append(e)
            pr.append(margins)
            para=cell.paragraphs[0];para.paragraph_format.space_before=Pt(1);para.paragraph_format.space_after=Pt(1);para.paragraph_format.line_spacing=1.05
            run=para.add_run(str(value));run.font.size=Pt(8.5);run.bold=ri==0
            if str(value) in ('BLOCK_CONTRAINDICATED','MODERATE_WINDOW','MEDICATION_CHANGE'):run.font.size=Pt(7.5)
    D.add_paragraph().paragraph_format.space_after=Pt(0)
    md.extend(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |'])
    md.extend('| '+' | '.join(str(v).replace('\n','；') for v in row)+' |' for row in rows);md.append('')

D.add_paragraph('M08 确定性医疗安全规则\n特殊人群门禁与DSSI相互作用引擎\n工程规格',style='Title')
md.append('# M08 确定性医疗安全规则 特殊人群门禁与DSSI相互作用引擎 工程规格\n')
p('V1.0候选版　2026年11月2日')
p('候选集合 ARCH-20261102-V1.4-CANDIDATE。契约基线仍为1.4.0-candidate.1，本次增量标识M08-1.0-candidate.1。本文供架构、医学安全、M02、M04、M07、M09、M11、M17及QA共同评审。')
p('M08集中拥有安全规则及其版本化裁决权。每次个体化动作必须取得绑定精确事实版本、动作和计划版本的确定性回执；发现风险即停止依赖动作，规则缺失即等待规则。LLM不得补阈值、判定禁忌或解除门禁。本文与代码包处于S1候选阶段，不能据此用于生产或宣称临床有效性。')
h('1 基线对齐与模块边界')
table(['对象或职责','唯一权威与本规格约束'],[
 ['红旗 人群 DSSI UL 变化率和Evidence Sufficiency','M08规则权威。M16提供受控来源；专业Owner与M17审批不因登记规则而自动完成。'],
 ['事实与资格','M02提供当前decision_eligible投影及不可变fact_version_ref；M08不写HealthFact，不将AI假设作为事实。'],
 ['运行和路由','M04 Pre-Gate与Verifier调用同一M08接口。L1至L3、付费状态和局部替换均不能绕过。'],
 ['计算与求解','M07执行Decimal计算和单位换算；M09求解受M08硬约束约束。M08不重新生成热量或配餐数值。'],
 ['审核与激活','M17拥有ReviewWorkItem和ProfessionalReviewDecision；M11拥有正式PlanVersion和激活事务。M08 PASS不等于T1激活。']],[4,13])
p('对齐依据：总控V1.4第4、9、10章；M02 V1.2第6、8、11、13章；M04 V1.1第2、3、5、6、10、11章。所有正式T1继续要求独立技术验证、匹配资质的专业审核和用户或合法代表确认。原规范与原Word文件保持原样。')

page('2 规则发布与不可变注册表')
p('规则身份为tenant_id、release_ref、rule_id、rule_version。发布清单绑定baseline_release_ref、manifest_sha256、引擎合同版本、来源版本、适用地域、人群和生效区间。更正必须产生新规则版本及新发布引用，禁止覆盖旧正文。')
table(['发布步骤','必须形成的证据','不满足时'],[
 ['DRAFT登记','六类核心规则及TTL和变化率子表按注册表精确关联，来源、单位、适用范围完整','不得参与求值'],
 ['完整性核验','每条规范化JSON的spec_sha256、规则清单manifest_sha256、子类与registry一一对应','WAIT_RULE'],
 ['专业及架构批准','匹配专业Owner的批准引用；生产发布还需签名、适用地域、证据有效期','WAIT_RULE'],
 ['封印与发布','独立publisher Port核验清单与签名后追加m08_release_seals；封印后禁止插入或修改规则','禁止补行或复用旧发布'],
 ['撤回','追加m08_release_revocations，提升运行规则高水位并通知依赖扫描','旧回执不能授权新动作']],[3,10.5,3.5])
p('数据库内的规则表全部追加式，不授予运行期M08、M04、M02发布写权限。发布与seal写入使用同一release行锁和短READ COMMITTED事务；事务并发、签名验证与所有子表完整性仍须集成验收。SQL非空seal检查只防空发布，不能代替publisher Port的内容核验。')
p('生产激活条件为scope=PRODUCTION、approval_status=APPROVED、enabled=true、有效签名和批准引用、已封印、未撤回且当前时刻属于左闭右开生效区间。生产缺任一条件返回WAIT_RULE。不可把SYNTHETIC_TEST_FIXTURE改名为APPROVED沿用原发布引用。')
p('沙箱规则始终保存enabled=false、production_enabled=false。只有部署环境为SYNTHETIC_DEV_SANDBOX_ONLY、合成测试开关开启、主体被可信夹具注册为合成主体、清单哈希一致四项同时满足，参考求值器才在内存允许使用。环境和主体资格来自受控配置及M01适配器，客户端不得传开关。')
h('2 1 M02策略存储的兼容关系',2)
p('m02_freshness_policies继续作为原有用途窗口存储，不建立第二个阈值权威。新增m08_m02_freshness_bindings把投影策略绑定M08精确规则版本。生产M02 Port必须核验绑定、M08有效发布和当前授权，旧视图不能单独证明规则已经获准。本次不修改原M02视图，不把合成TTL写入M02正式策略。')

page('3 确定性求值协议与回执')
p('服务接口为EvaluateSafety，内部供M04_PRE_GATE、M04_VERIFIER及M17_TECHNICAL_VERIFIER调用。输入只接收经过M01和M02 Port核验的投影；结构校验不构成身份认证。PUBLIC T0不得使用带主体的本接口读取健康事实。')
table(['输入分组','必填与规范'],[
 ['身份与用途','tenant_id、subject_ref、内部subject_person_id、purpose、authorization_epoch和guard_receipt_ref；与TrustedContext逐项一致且未过期。'],
 ['绑定及幂等','evaluation_idempotency_key、caller、plan_version_ref、action_ref、action_code、确定性编译的action_features；禁止用自由文本绕开动作编码。'],
 ['规则与时钟','rule_release_ref、rule_manifest_sha256、as_of带时区；local_date与Asia/Shanghai一致，重放使用原as_of。'],
 ['事实','精确fact_version_ref、值与单位、采样时刻和精度、source_tier、sample_context、decision_eligible、用途和资格到期时刻、M02资格回执。'],
 ['候选行动','全部药物活性成分、ATC、标准通用名、途径剂型、全部补充剂和食材成分、完整给药时间序列、日剂量、营养累计及器官专业边界。'],
 ['安全与完整性','结构化安全线索及原陈述引用；药物、暴露、红旗筛查和营养清单完整标志。未提供清单不表示没有用药。']],[3.4,13.6])
p('输出固定包含rule_eval_receipt_ref、input_sha256、output_sha256、engine_version、规则发布与清单哈希、主体、动作、计划版本、evaluated_at、命中规则及版本、population_tags、required_roles、suspend_item_refs、fact_version_refs和安全消息码。blocking_path使用RFC6901 JSON Pointer语法；已存在数组项目使用输入索引。缺失指标指向/facts并由required_metric_code明确所缺指标，不虚构数组索引。')
table(['裁决','下游行为'],[
 ['PASS','仅本次安全检查通过。仍进入M17和M11各自门禁。'],['WAIT_RULE','缺失、撤回、过期、不适用或不可信规则；阻断依赖动作。'],
 ['HOLD_FOR_CLINICIAN','资料缺失、疑似ADR、人群或严重相互作用；暂停并创建M17专业转交。'],
 ['BLOCK_CONTRAINDICATED','动作禁用、平台绝对阻断或超硬上限；专业审核不能覆盖，必须修改动作或新批准规则后重评。'],
 ['EMERGENCY_REDIRECT','立即急症分流，停止动作及普通规划，不等待M17队列或资料补齐。']],[4.2,12.8])
p('聚合优先级为EMERGENCY_REDIRECT > BLOCK_CONTRAINDICATED > HOLD_FOR_CLINICIAN > WAIT_RULE > PASS。必须保留全部次级命中，不能因高优先级结果丢失ADR暂停义务。缺资料只能降低行动权限，不能清除已有风险。')

page('4 求值顺序 幂等与跨模块动作')
p('处理顺序为当前授权复核、引擎ADR不变量、规则发布校验、急症筛查、动作资料前置、五类人群复合推导、DSSI、UL、TTL及变化率、完整义务聚合。已获准且已缓存的独立红旗包可先做紧急分流；包不可用时停止个体化动作并提示按症状寻求紧急评估，不让LLM自行判定CLEAR。')
p('相同规范化输入、事实版本、规则清单、engine_version及as_of产生相同结果。规范化采用PY_JSON_V1排序键JSON：拒绝浮点、非有限数与猜测单位，小数使用十进制字符串，时间转为固定带时区表示，集合字段排序、数组保留语义顺序。跨语言实现须通过相同黄金样例，不能自称RFC8785兼容。')
p('参考实现的回执地址为m08eval:sha256:加上输入与输出摘要的联合SHA256。它是不可变值与内容寻址引用，不是电子签名或授权票据。生产Port在成功提交回执、精确事实关联、幂等登记、暂停义务、审计和Outbox后才返回成功。提交失败返回服务错误并保持动作不可执行；不能伪造已持久化回执。')
table(['触发点','M04或下游必须执行'],[
 ['Pre-Gate','提交模型调用和规划前检查已知风险；新报症状直接走安全Port，不先运行普通Planner。'],
 ['Verifier','对M07复算与M09候选方案的实际动作、完整清单和新PlanVersion重新求值；不得复用仅筛查阶段的PASS。'],
 ['安全挂起','先持久化本地停止标志并阻断派发，向M17创建独立ReviewWorkItem；转交失败重试可靠事件，停止标志不能因此失效。'],
 ['恢复或激活','重验授权epoch、事实资格、规则撤回和清单、专业资格、计划版本；失配重新求值，不直跳执行。'],
 ['外部副作用','按稳定业务幂等键暂停平台可控干预；已出站的结果单独对账。不得自动停改处方药，不将暂停平台补充剂等同撤销处方。']],[3.2,13.8])
p('同tenant、subject、idempotency_key同hash返回原回执；异hash拒绝并审计。请求超时只能查回执，不重复发起具有副作用的动作。求值器本身是纯函数，转交和暂停由Owner Port执行，不能把函数返回当作已完成实际暂停。')
p('生产收到结构无效或认证失败请求，返回受控错误且不泄露主体回执。所有可授权的安全业务结果，包括WAIT_RULE，均生成不可变回执。网络不可达与持久化故障属于技术失败，调用方一律禁止继续动作。')

page('5 五类特殊人群复合门禁')
p('正向人群标签只由decision_eligible事实和可验证年龄推导。未知、拒答、过期或冲突不是false；任一动作必需槽位不能证明为可用时HOLD。疑似风险线索可以保守触发暂停，但不能据此清除标签或登记临床诊断。年龄按经核验出生日期和本地日期计算周岁，拒绝未来日期、缺日期及擅自推断监护关系。')
table(['标签','合成基线触发条件','禁止动作与锁定','M17必须匹配角色'],[
 ['儿童青少年','年龄 < 18岁','减重热量缺口、禁食、生酮、未核准补充剂','儿科执业医师 AND 注册营养师'],
 ['孕产哺乳','PREGNANT或POSTPARTUM或LACTATING为true','减重热量缺口、禁食、生酮、未核准补充剂','产科执业医师 AND 注册营养师'],
 ['复杂慢病','经核验活动慢病数 >= 2','禁食、生酮、未核准补充剂；病种边界累加','匹配病种的执业医师 AND 注册营养师'],
 ['多重用药','并用活性成分去重后 >= 5','未核准补充剂、平台自主处方变更','临床药师 AND 执业医师'],
 ['严重肝肾异常','eGFR < 30 mL/min/1.73m2或明确严重肝病或透析','禁食、生酮、高蛋白、未核准补充剂；锁定器官边界','肾内及肝病专科按命中累加 AND 注册营养师']],[2.2,4.1,6,4.7])
p('这些数值仅为合成夹具；严重肝病不由单次转氨酶推断，低eGFR不由本引擎宣告CKD诊断，复杂慢病的正式病种及分级仍由专业发布规则定义。POSTPARTUM是有效期内专业确认的状态事实，不在本次发明产后时长。固定复方药必须先通过受控词典拆为活性成分，再去重计数。')
p('五类标签分别求值，结果取并集；禁止动作取并集；各营养边界取交集；审核角色要求按AND累加。交集为空、不同单位未获确定性换算或不同医嘱冲突时HOLD，不选较宽上限。无标签也不豁免全人群T1审核。')
p('器官限蛋白、限钾、限钠、限磷必须来自有效专业医嘱，含上下界、单位、批准引用、有效期及精确PlanVersion。缺边界时禁止依赖配餐；超边界即BLOCK。不能给所有肝肾异常一律低蛋白，透析等不同场景由专业医嘱确定。')
p('M17适配器核验执业地域、资质有效期、专科与动作scope、分派、COI、技术与专业独立性、事实及规则hash和计划版本。通用医师角色不能冒充儿科或器官专科角色。m08_review_roles_satisfied只核对已认证回执投影的角色完备性，不解除安全状态。')

page('6 二十条核心红旗开发夹具')
p('以下是20项结构化测试线索，不是完整急诊诊断标准，也不能把未命中当作排除急症。每条命中返回EMERGENCY_REDIRECT；规则版本均为1。数值生命体征阈值、组合症状和儿童孕产分层须另行专业发布。')
table(['规则ID','受控信号码','合成测试语义'],[[r['rule_id'],r['signal_code'],r['label']] for r in seed['red_flag_rules']],[2,8.1,6.9])
p('症状抽取可产生候选，最终线索需确定性结构化与回源引用。未知信号、未完成红旗筛查或原文无法核验均HOLD；紧急阳性不得等候报告补齐。红旗与ADR同时存在时先急症分流，同时保留相关干预暂停义务。')

page('7 DSSI匹配模型与严重度')
p('DSSI逐药物活性成分乘全部补充剂、营养素及特定食材成分求值。匹配键为精确ATC或经受控字典确认的标准通用名、途径、剂型、成分、剂量范围、时间序列、适用人群及规则发布。ATC类别只能用于召回，不能自动把某个具体药物规则扩展到整类。名称模糊、复方未拆解、剂型不明、未知成分和未覆盖配对均不得默认安全。')
table(['严重度','确定性处置','例外限制'],[
 ['ABSOLUTE_BLOCK','BLOCK_CONTRAINDICATED；阻断该平台干预组合','本包为平台合成绝对阻断夹具，不能冒称所有配对都是药品标签法定禁忌。'],
 ['SERIOUS','HOLD_FOR_CLINICIAN；临床药师AND医师审核','西柚、圣约翰草、红曲米、维生素K变化和高剂量鱼油均按具体情境审核。'],
 ['MODERATE_WINDOW','缺完整时间表或任一时间对违反则HOLD','只有全部给药时间对均满足方向间隔，且其余门禁通过，才可PASS。']],[3.4,6,7.6])
p('左甲状腺素口服片与钙或铁使用至少4小时双向间隔的说明书依据；镁的4小时在本包仅是保守合成夹具，正式规则须核对具体制剂。环丙沙星与钙铁镁使用药物在成分前至少2小时或在其后至少6小时的方向窗口。边界使用>=；差1秒即不满足。不能把所有药物统一改成4小时。')
p('每日多次给药必须展开完整、带时区的时间序列，涵盖跨日与前后剂量；没有完整序列则挂起。已核对的药品说明书来源见第16章。时间错开不能消除酶诱导或酶抑制等严重相互作用，西柚及圣约翰草不允许仅靠间隔自动放行。')
p('维生素K与华法林条目意味着避免未经审核的显著摄入改变和维持稳定摄入，不要求禁止所有绿叶蔬菜。高剂量鱼油阈值3000 mg EPA+DHA/day仅用于测试“剂量条件+保守审核”分支，不能解释为临床通用出血阈值或DRIs UL。5-HTP的绝对阻断是平台测试动作政策，未证明所有配对具有同一证据等级。')
p('30条矩阵全部为版本1、SYNTHETIC_TEST_FIXTURE、enabled=false。源资料仅支撑相互作用或风险方向，不能视为已经批准本项目严重度、剂量门槛或人群适用性。')

for start,end,title in [(0,15,'8 DSSI矩阵 第一部分'),(15,30,'9 DSSI矩阵 第二部分')]:
    page(title)
    rows=[]
    for r in seed['dssi_rules'][start:end]:
        effect=('绝对阻断' if r['severity']=='ABSOLUTE_BLOCK' else '严重挂起' if r['severity']=='SERIOUS' else
                '药前2h或药后6h' if r['drug_name']=='ciprofloxacin' else '双向至少4h')
        rows.append([r['rule_id'],r['drug_name']+'\n'+r['drug_atc'],r['ingredient_code'],effect+'\n'+','.join(r['source_refs'][:-1])])
    table(['规则ID','药物及ATC','补充剂或食材','处理与来源索引'],rows,[2,5,4.4,5.6])
    p('所有配对均限定口服及具体制剂核验；标准名只用于机器匹配，展示名由药物词典提供。任何生产启用必须新建经医学专业Owner批准的发布，不得沿用本沙箱发布身份。')

page('10 ADR确定性暂停与禁止排毒解释')
p('当用户上报干预后新发皮疹、恶心呕吐、腹泻、心悸、乏力加重或肝肾指标恶化时，即使因果尚不明确、来源为用户自述、规则发布不可用，也触发引擎不变量ADR-HARD-001版本1。此规则仅作保守安全暂停，不宣告药物因果或临床诊断。')
table(['输出或动作','不可变要求'],[
 ['状态与原因','status=HOLD_FOR_CLINICIAN；reason_code=SUSPECTED_ADR_HOLD。原因码不增加第六种顶层状态。'],
 ['暂停范围','有明确相关干预时列入suspend_item_refs；关联不明时暂停本次平台候选干预并阻断继续新增，等待专业定位。'],
 ['立即处置','Owner Port持久化暂停，阻止M07/M09继续产生依赖建议及M11激活；向M17提交药师和医师审核任务。'],
 ['急症叠加','严重过敏或意识异常等红旗同时存在时EMERGENCY_REDIRECT优先，保留ADR暂停项和专业处置记录。'],
 ['沟通铁律','禁止生成“正常好转排毒反应”“正常赫氏反应”或鼓励忍受后继续加量的解释；不能用停用建议替代处方医师判断。'],
 ['恢复条件','M17定位相关项与处置、新的可用事实及规则、更新计划版本后重新求值；超时、聊天安慰、LLM复盘或单纯用户确认均不能清除HOLD。']],[3.2,13.8])
p('可信ADR原陈述进入受控事实提案或症状事件；即使尚未成为decision_eligible事实，也可用于单向提高保护级别。未发生症状、症状与干预时间未知或关联不清时，不自动判无ADR，转人工核对。平台不得自主停改处方药；相关用药处置由有权限的医师和药师决定。')
p('输出只提供安全消息码和受控模板槽位，不让生成模型自由解释安全裁决。推荐模板为“出现了新的不适，相关平台干预已暂停或暂不继续；请联系专业人员评估。若伴呼吸困难、意识异常等紧急表现，请及时寻求急救。”实际展示“已暂停”必须以暂停Port提交回执为前提。')
p('本次测试逐项覆盖七个ADR信号码、无可用规则包仍挂起、关联项暂停、ADR与急症并存及固定安全消息码。模板发布还应对自然语言生成通道实施禁止覆盖的响应合同，不能仅靠关键词黑名单。')

page('11 营养UL与器官硬边界')
p('M07负责成分解聚合、化学形式和单位的确定性换算；M08对完整摄入窗口及食物、强化食品、补充剂、药品来源核查上限。UL不是推荐摄入量、治疗剂量或对疾病人群的安全承诺。未知UL不是无限安全，特定人群没有适用条目时WAIT_RULE或专业挂起。')
p('以下数值是美国FNB资料的成人19至50岁一般人群合成参考夹具，不冒充中国DRIs。孕产哺乳、儿童、51岁及以上、严重器官异常均不得套用本表。地域、化学形式、来源口径或单位不匹配时阻断，禁止把IU、DFE、盐质量和元素质量直接相加。')
rows=[]
for r in seed['nutrient_ul_bounds']:
    rows.append([r['nutrient_code'],r['ul_value'] or '未建立',r['unit'],r['basis']])
table(['营养素','测试上限 每日','单位','来源口径'],rows,[4.4,3.1,3.2,6.3])
p('TOTAL计入全部来源；SUPPLEMENT_FORTIFIED用于补充及强化的规定形式；SUPPLEMENT_MEDICATION的镁UL不计天然食物中的镁。本包维生素A仅预成型视黄醇，叶酸仅合成叶酸而非总DFE。正式发布必须逐条核实来源口径，不能只按营养素名字查一列数字。')
p('累计量>UL才触发UL_EXCEEDED并BLOCK；等于UL只表示此项上限未超，其他门禁仍有效。器官医嘱上下界与UL等所有适用硬边界取交集，空交集或医嘱缺失挂起。补充剂剂量调整和食材替换必须重新累计全部来源。')

page('12 动作资料前置 TTL与显著变化率')
table(['动作','最低资料要求','缺失处置'],[
 ['全部动作','年龄及孕产哺乳状态、慢病分层、肝肾风险、完整用药及暴露清单、完成红旗筛查','HOLD，不将UNKNOWN当阴性'],
 ['NUTRITION_PLAN','上述资料及体重、身高、完整日营养累计；特殊人群另需专业医嘱','阻断依赖计算与求解'],
 ['SUPPLEMENT_START','上述资料及过敏核对、实际成分、每日剂量、剂型、完整摄入和必要给药时间','禁止空项目或遗漏UL累计'],
 ['MEDICATION_CHANGE','仅生成受控专业转交；平台不自主处方变更','多重用药门禁阻断并匹配药师及医师']],[3.3,10,3.7])
p('Evidence Sufficiency按动作、风险层、主体范围、来源层级、方法和时间精度选择规则。M02的decision_eligible是必要条件，不能替代M08的动作特定要求。完整清单标志必须由M02可信采集回执支持，不能让用户或模型自报true直接获准。')
table(['TTL候选','本沙箱具体值','原候选保留方式'],[
 ['单次血糖','24小时','原PROPOSED不变'],['血常规','30天','原PROPOSED不变'],
 ['有机酸','90天','保留90至180天范围，沙箱取90天以确定性测试'],['菌群','90天','由原合并候选拆为独立条目'],
 ['基因位点原始观察','no_expiry=true','仅原始位点，不外推解释或行动规则长期有效']],[3.8,5,8.2])
p('TTL按purpose、source_tier、sample_context精确匹配，以采样时刻计算左闭右开窗口；恰达TTL即过期，DATE或UNKNOWN不能补午夜，未来采样不可用，半衰期未批准保持NULL。五个TTL种子只是合成策略，既有policy_candidates.json不修改、不升级为APPROVED。')
p('变化率由可比前后值计算(new-old)/abs(old)，仅当前值非零、单位确定、方法与采样上下文可比、时间窗满足发布规则时有效。否则返回NULL语义及CHANGE_UNDEFINED或CHANGE_NOT_COMPARABLE。沙箱仅提供GLUCOSE绝对变化率>=0.30、间隔60秒至24小时的测试条目，不作为医学显著性标准。正式其他指标缺规则必须WAIT_RULE。')

page('13 PostgreSQL16核心表结构')
p('唯一可执行DDL在SingleSource/core_contracts.sql的M08增量块。fm_v14隔离Schema、合成库名称和显式synthetic_ddl开关继承原防护。下表列核心物理字段；完整类型、NOT NULL、CHECK、索引、外键、触发器及GRANT以该SQL为准，不复制第二份DDL权威。')
table(['物理表','核心字段与约束'],[
 ['m08_rule_releases','tenant_id uuid + release_ref text主键；release_version bigint>0；baseline_release_ref；manifest_sha256；engine_contract_version；environment_scope；approval_status；enabled默认false；professional_approval_refs text[]；signature_ref；valid_from/valid_until timestamptz；created_at；created_by_actor_ref。'],
 ['m08_rule_registry','tenant、release、rule_id、rule_version联合主键；rule_kind；source_refs text[]非空；payload_schema_ref；spec_sha256。外键绑定release；类别进入子表复合外键。'],
 ['m08_red_flag_rules','统一规则四键；rule_kind固定RED_FLAG；signal_code text；emergency_route_code；predicate jsonb对象。'],
 ['m08_special_population_gates','统一规则四键；rule_kind固定POPULATION；五值population_tag；predicate jsonb；forbidden_actions text[]；required_roles非空；role_bindings jsonb专科映射；hard_boundary_codes。'],
 ['m08_dssi_rules','统一规则四键；rule_kind固定DSSI；drug_atc格式；drug_name；ingredient_code；route；formulation_scope；severity三值；before_seconds/after_seconds正整数；dose_trigger numeric及dose_unit配对；required_roles非空。'],
 ['m08_nutrient_ul_bounds','统一规则四键；rule_kind固定UL；nutrient_code；chemical_form；jurisdiction；age_min_years/age_max_years_exclusive；life_stage；ul_value numeric正数或NULL且须absence_reason；unit；basis三值；window_seconds正整数。'],
 ['m08_action_evidence_preconditions','统一规则四键；rule_kind固定EVIDENCE；action_code；required_metrics text[]；require_medication_inventory/require_exposure_inventory/require_red_flag_screen boolean默认false；missing_status固定HOLD_FOR_CLINICIAN。']],[5.1,11.9])
p('全部规则子表使用(tenant_id,release_ref,rule_id,rule_version,rule_kind)复合外键绑定registry，防止将UL行登记成DSSI或混用发布版本。公共来源、Schema和hash只保存在registry。DSSI和UL及Evidence查询建立复合索引；事实数值不进入索引键或公共日志。')

page('14 支撑表 权限与事务约束')
table(['表或机制','工程约束'],[
 ['m08_freshness_rules','四键及固定FRESHNESS类别；metric_family、purpose、source_tier、sample_context；ttl_seconds正数与no_expiry二选一；half_life_seconds可空。'],
 ['m08_metric_change_rules','四键及固定METRIC_CHANGE；metric_code、unit、absolute_rate_ge正numeric；比较间隔上下界正整数且有序。'],
 ['m08_release_seals与revocations','tenant/release主键，封印/撤回时刻和独立回执引用；外键到release；追加式。'],
 ['m08_m02_freshness_bindings','tenant/policy_id主键；M02策略外键；M08 FRESHNESS精确复合外键；projection_receipt_ref。'],
 ['m08_eval_receipts','tenant/receipt_ref主键；同主体幂等键唯一；输入输出hash；请求与实际release；engine、plan/action、purpose、auth epoch、guard；五值status；matches JSON数组；标签、角色、暂停数组；时刻、消息码及production_usable默认false。缺发布允许resolved_release_ref为空。'],
 ['m08_eval_receipt_facts','tenant/receipt/fact_version主键；分别以tenant+subject复合外键约束回执和M02不可变事实版本，防止跨主体引用。'],
 ['RLS与单写者','所有新增物理表ENABLE及FORCE RLS。规则限定tenant；敏感回执按HEALTH_READ，写入按TASK_RUN及M08角色。M04无规则或回执写权限。'],
 ['不可变与封印','UPDATE/DELETE触发append_only；封印后registry与子表禁止INSERT。运行M08角色没有规则发布INSERT权限。']],[5.1,11.9])
p('规则写入者是M08治理发布Port，由经审议的部署权限执行；本次不创建可登录发布账户。自定义GUC只承载已验证上下文，不是签名凭证。数据库超级用户、表Owner和任意SQL接口仍是独立信任边界，不能由FORCE RLS证明其无法篡改。')
p('回执的matches字段由严格Pydantic/JSON Schema核验，每条包含rule_id、rule_version、status、reason_code、blocking_path、required_roles、affected_item_refs。JSONB只承载受版本化Schema管理的受控载荷；API与publisher Port仍须校验每项，SQL数组类型检查不能替代完整业务Schema。')
p('生产提交Port应在同一短事务写回执、fact links、暂停义务、M00审计与Outbox；M17排队或外部通知在提交后执行并去重。候选DDL与参考纯函数不宣称已实现此Port。需要另测事务失败回滚、同键异载荷、发布并发、撤回竞态和跨主体权限。')

page('15 沙箱使用 验收与退出条件')
p('沙箱JSON覆盖20红旗、5人群、30 DSSI、12个有值UL与维生素K未建立UL语义、5 TTL、1变化率以及3个动作前置规则。每行和发布均显式SYNTHETIC_DEV_SANDBOX_ONLY / SYNTHETIC_TEST_FIXTURE / enabled=false。SQL导入器使用psql的seed_tenant变量，必须在新建fm_v14_synthetic_*库且两个显式开关开启后执行，导入后仍不封印、不生产启用。')
p('参考求值器仅验证JSON闭集夹具，不接数据库或模型。正向基准可得到PASS以避免全部WAIT_RULE；未知药物、未知成分或未覆盖药物成分配对仍WAIT_RULE。它不认证用户、不执行停药、不创建M17工单、不签名或持久化回执，production_usable始终false。')
table(['断言组','必须证明的负向行为'],[
 ['规则与环境','生产、关闭开关、真实主体、缺失/撤回/过期/篡改发布均阻断；原TTL候选保持禁用。'],
 ['人群与证据','生日边界、未知状态、失效事实、五标签叠加、角色AND、器官缺医嘱与超边界。'],
 ['DSSI与ADR','30配对逐条命中；时间窗前后方向、差1秒、多次剂量；七ADR逐条暂停及急症优先。'],
 ['UL与变化率','全部有值UL逐条超限；跨来源累计、镁食物排除、未知单位或形式、特殊人群不得套成人值；前值0和不可比阻断。'],
 ['回执与审核','重复输入同回执；调用阶段或版本变化产生新回执；资质、角色、COI、独立性、地域、计划及证据版本失配拒绝。'],
 ['数据库待执行','PG16实际DDL及权限、seal后插入、重复版本、跨tenant/subject、同事务失败、并发发布/撤回与幂等；NOT_RUN不得写PASS。']],[3.1,13.9])
p('实际结果统一见m08_验证结果.json及tests/m08_test_results.txt；本轮旧测试继续回归，新增结果不覆盖历史验证结论。tests/pg16_m08_regression.sql用于未来真实PG16集成，不能用Python静态字符串检查替代。')
p('生产退出条件：平台、M08医学安全Owner、M02、M04、M07、M09、M11、M17及安全隐私完成职责和发布审批；逐规则临床来源、地域、人群和剂型签核；真实PG16权限、事务、竞态及恢复验证；M17/M11全链路独立测试；无未关闭P0。当前不满足生产退出条件。')

page('16 来源索引与交付定位')
p('本地基线来源：01_项目总控与唯一架构基线裁决清单_V1.4候选版；02_M02健康事实双时态主库与假设物理分表工程规格_V1.2候选版；03_M04复杂度三级路由与核心自主运行PEV架构设计_V1.1候选版；policy_candidates.json。核对范围与原件保护指纹保存在本工作区，原件不改写。')
p('以下外部来源在2026年11月2日核对，支持相互作用及UL的资料方向。所有阈值和平台严重度仍属于待审议的合成夹具；美国资料不自动产生中国生产适用性。生产发布应保存具体版本、章节、内容hash、撤回监测及专业批准引用。')
for code,url in seed['sources'].items():
    if code not in ('FIXTURE','PROJECT'):p(code+'　'+url)
h('16 1 同源文件',2)
p('SingleSource/core_contracts.sql：完整PG16隔离DDL及M08增量。core_schemas.py：严格输入输出与规则Pydantic契约。core_contracts.schema.json：由generate_contracts.py导出。m08_synthetic_seed_rules.json及.sql：沙箱夹具及受保护导入入口。m08_reference_evaluator.py：纯合成参考求值器。tests/test_m08_safety.py：负向安全和边界断言。')
p('规则JSON是种子资料源，build_m08_assets.py可重建同源SQL导入文本；统一契约生成器只维护JSON Schema与既有PEV边表，不把医学候选值提升为生产规则。所有候选文件SHA256和新增对象Owner登记随验证记录更新，基线版本与CR状态保持候选。')

name='04_M08确定性医疗安全规则与DSSI相互作用引擎工程规格_V1.0候选版'
(B/(name+'.md')).write_text('\n'.join(md)+'\n',encoding='utf-8')
D.core_properties.title='M08 确定性医疗安全规则 特殊人群门禁与DSSI相互作用引擎 工程规格'
D.core_properties.author='项目方案工作区'
D.core_properties.subject='ARCH-20261102-V1.4-CANDIDATE 增量工程规格 S1未审批'
D.save(B/(name+'.docx'))
print(B/(name+'.docx'))
