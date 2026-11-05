"""Author two engineering candidate documents, preserving previous deliverables."""
from pathlib import Path
import json
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
B=Path(__file__).resolve().parent;SS=B.parents[1]/'00_权威合同_SingleSource'
SEED=json.loads((SS/'m16_synthetic_pathway_seed.json').read_text(encoding='utf-8'))
class Spec:
    def __init__(self,module,title):
        self.doc=Document();self.md=['# '+title+'\n'];self.module=module
        sec=self.doc.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7)
        sec.top_margin=sec.bottom_margin=Cm(1.8);sec.left_margin=sec.right_margin=Cm(2)
        for name,size in [('Normal',10),('Title',20),('Heading 1',14),('Heading 2',11.5)]:
            st=self.doc.styles[name];st.font.name='Microsoft YaHei';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
            st._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'Microsoft YaHei')
            st.paragraph_format.space_after=Pt(6);st.paragraph_format.line_spacing=1.12
            if name!='Normal':st.font.bold=True;st.paragraph_format.keep_with_next=True
        for e in list(self.doc.styles.element.iter(qn('w:pBdr'))):e.getparent().remove(e)
        self.doc.add_paragraph(title,style='Title')
        footer=sec.footer.paragraphs[0];footer.alignment=2;r=footer.add_run(module+' V1.0候选版  S1未审批  |  ');r.font.size=Pt(8)
        fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
    def p(self,text):
        x=self.doc.add_paragraph(text);x.paragraph_format.widow_control=True;self.md.append(text+'\n')
    def h(self,text):self.doc.add_heading(text,1);self.md.append('## '+text+'\n')
    def page(self,text):
        x=self.doc.add_heading(text,1);x.paragraph_format.page_break_before=True;self.md.extend(['<!-- PAGEBREAK -->\n','## '+text+'\n'])
    def t(self,heads,rows,widths):
        rows=list(rows);t=self.doc.add_table(rows=1,cols=len(heads));t.autofit=False
        for col,w in zip(t.columns,widths):col.width=Cm(w)
        borders=OxmlElement('w:tblBorders')
        for side in ['top','left','bottom','right','insideH','insideV']:
            e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
        t._tbl.tblPr.append(borders)
        for ri,values in enumerate([heads]+rows):
            row=t.rows[0] if ri==0 else t.add_row();row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            if ri==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
            for ci,v in enumerate(values):
                cell=row.cells[ci];cell.width=Cm(widths[ci]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                pr=cell._tc.get_or_add_tcPr();sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DCE6F1' if ri==0 else 'F5F7FA' if ri%2==0 else 'FFFFFF');pr.append(sh)
                margins=OxmlElement('w:tcMar')
                for side in ['top','left','bottom','right']:
                    e=OxmlElement('w:'+side);e.set(qn('w:w'),'70');e.set(qn('w:type'),'dxa');margins.append(e)
                pr.append(margins)
                p=cell.paragraphs[0];p.paragraph_format.space_before=Pt(1);p.paragraph_format.space_after=Pt(1);p.paragraph_format.line_spacing=1.05
                r=p.add_run(str(v));r.font.size=Pt(8.5);r.bold=ri==0
        self.doc.add_paragraph().paragraph_format.space_after=Pt(0)
        self.md.extend(['| '+' | '.join(heads)+' |','| '+' | '.join(['---']*len(heads))+' |'])
        self.md.extend('| '+' | '.join(str(v).replace('\n','；') for v in row)+' |' for row in rows);self.md.append('')
    def save(self,name):
        self.doc.core_properties.title=self.doc.paragraphs[0].text;self.doc.core_properties.author='项目方案工作区'
        self.doc.core_properties.subject='ARCH-20261102-V1.4-CANDIDATE S1工程规格候选'
        self.doc.save(B/(name+'.docx'));(B/(name+'.md')).write_text('\n'.join(self.md)+'\n',encoding='utf-8')
        print(name)

def m16():
    s=Spec('M16','M16 受控循证知识库\n六大功能医学代谢通路图谱\n与超纲隔离检索工程规格')
    p,h,page,t=s.p,s.h,s.page,s.t
    p('V1.0候选版　2026年11月2日　M16-1.0-candidate.1')
    p('本规格供M16、M04、M02、M07、M08、M17、数据架构及QA共同评审。基线为ARCH-20261102-V1.4-CANDIDATE第4、6、9章，沿用PostgreSQL16单一结构化底座、pgvector HNSW、pg_search词法检索及递归CTE，不新建独立图数据库或向量权威库。')
    p('M16只维护通用、非个人的受控医学知识。图谱的生化邻接、指标关联和机制解释不能变成患者诊断或补充剂处方。患者特定通路失衡与根因候选只写入M04的m04_clinical_hypotheses，经M02精确事实、M07算子、M08规则与M17专业审核约束。当前交付为S1候选和合成开发夹具，不是生产发布。')
    h('1 权威边界与名称兼容')
    t(['模块或对象','权威职责与禁止事项'],[
      ['M16知识','唯一写入Owner：正式切片、来源版本、通用节点、通用边、隔离检索与本模块策展记录；不得保存subject、患者数值、疾病概率或剂量。'],
      ['M02与M07','M02提供decision_eligible事实及资格回执；M07提供可复算数值和比值。M16不重写事实、不用LLM补算。'],
      ['M04与M03','M04拥有患者假设；M03展示源事实和趋势，不把假设或图谱邻接转存为事实。'],
      ['M08与M17','M08独占安全阈值和动作门禁；M17提供独立专业审核。M16安全边只持M08精确绑定。'],
      ['旧kg与新m16命名','本轮规范表为m16_kg_nodes / m16_kg_edges。旧kg_nodes / kg_edges及m16_knowledge_chunks保留历史结构、冻结运行角色写入，不维护两套活跃图。']],[3.6,13.4])
    p('新读Port统一查询受发布过滤的新表或m16_kg_nodes_legacy_projection及对应edges兼容读视图。旧表运行读写均冻结，仅发布/迁移角色可读归档；正式迁移需单独批准、逐对象对账、验证并切换。当前不重命名或删除存量表，不回填生产数据。')

    page('2 版本化表结构与发布门禁')
    t(['表','关键字段与关系'],[
      ['m16_knowledge_releases','tenant_id + release_ref主键；release_version；基线；环境；approval_status；enabled；manifest_sha256及不可变artifact_ref；专家批准引用及签名；有效期。'],
      ['m16_release_seals 及 revocations','发布封印和撤回分别追加；同release串行锁；封印后来源、节点、边、切片不得补行或更新。'],
      ['m16_evidence_sources','tenant/release/source_ref主键；source_version、规范URL、内容hash、研究设计、出版者、版本快照、出版日期、版权许可和撤稿核对时点。'],
      ['m16_kg_nodes','tenant/release/node_id主键；canonical_code发布内唯一；node_type、label、pathway_codes；METRIC必须有metric_code；来源与限制。'],
      ['m16_kg_edges','同发布起点、终点及可选酶节点复合外键；relation_type、pathway、证据分级、GRADE、来源；edge_semantics；条件码及M08绑定。'],
      ['m16_kb_canonical_chunks','正式知识切片；study_design、grade_level、evidence_tier、人群与排除范围、claim_scope、地域、语言、发布版本、精确来源与策展引用、内容hash、段落定位必填。'],
      ['m16_kb_staging_quarantine','外部材料只入隔离区；状态固定PENDING_EXPERT_CURATION；来源URL、抓取与脱敏回执、hash；eligible_for_rag=false；无向量列。'],
      ['m16_curation_decisions','本模块发布策展回执，引用M17的专业决定和资质；批准内容hash及目标新发布。不是第二套M17权威审核库。']],[5.2,11.8])
    p('完整PG16 DDL唯一入口为SingleSource/core_contracts.sql。新表全部ENABLE及FORCE RLS，规则按tenant隔离；个人假设附加HEALTH_READ/HYPOTHESIS_WRITE。运行M16仅能追加隔离材料；正式知识由M16发布角色写入，M04无知识写权限。')
    p('生产检索必须同时满足PRODUCTION、APPROVED、enabled=true、签名及专业批准引用、已封印、未撤回和有效期内。发布Port必须校验manifest、全部来源版本和内容hash、节点边完整性、人群及证据适用性，再封印并切换索引。SQL存在一行批准引用不等于完成验签。')

    page('3 图模型与递归CTE寻路合同')
    p('节点分为代谢物、酶、基因位点、辅因子、受控指标、菌群分类、表型、干预成分、反应、过程、转运体及安全条件。反应重化为节点：底物SUBSTRATE_OF反应，反应PRODUCES产物，酶CATALYZES反应，辅因子COFACTOR_OF反应；避免把营养素直接画成治疗箭头。')
    t(['边语义','允许解释','禁止推导'],[
      ['BIOCHEMICAL','在注明物种、组织、条件下的生化反应或催化关系','单个血或尿值不等同反应通量或酶活性'],
      ['ASSOCIATION','检测对象或研究关联，保留方法与研究人群限制','相关不等于因果；外周浓度不等于脑内或细胞内浓度'],
      ['ACTION_PREREQUISITE','平台拟议干预的先决条件，交M08判定','不改写人体代谢的发生先后规律'],
      ['SAFETY_CONSTRAINT','将高风险指标或动作转至M08规则和专业审核','M16不得自填“高值”阈值或自行解除HOLD']],[4.2,6.4,6.4])
    p('M16PathQuery固定release_ref、起点、体系、UPSTREAM或DOWNSTREAM、关系白名单。默认深度3，最大6；最大返回200条路径、frontier预算1000、展开预算5000、语句超时1500ms。这些是合成工程上限，不是已测得的性能SLA。反向检索仅改变遍历方向，不反转原关系的生物学含义。')
    p('m16_recursive_path_contract.sql提供参数化WITH RECURSIVE。每条路径携node_path和edge_path，拒绝已访问节点；同tenant与release联合过滤，体系与关系逐跳匹配，安全边默认不进入生化寻路。bounded MATERIALIZED在排序聚合之前截取最多展开预算加1，用哨兵检测不完整结果。')
    p('LIMIT只限制取出的路径，不能保证所有底层扫描成本。调用Port必须先用单独语句SET LOCAL statement_timeout，再执行查询；超时取消整条结果。缺发布WAIT_RELEASE，缺起点NOT_FOUND，预算超限TRUNCATED。TRUNCATED不能用于声称找全机制或生成完整临床推理，服务端不得把超时或空结果当安全CLEAR。')
    p('为保证可追溯，路径输出原始边ID、精确发布、方向、深度及截断原因；完整结果按深度和稳定ID排序。循环、分支爆炸、跨体系桥接和跨版本边必须分别验收；Apache AGE继续不进入首版必需项。')

    page('4 甲基化与一碳单位循环')
    t(['核心拓扑','酶与辅因子','观察及限制'],[
      ['丝氨酸 + THF → 甘氨酸 + 5,10亚甲基THF','SHMT；B6 PLP','叶酸单碳单位入口，不等同临床缺乏诊断'],
      ['5,10亚甲基THF → 5-MTHF','MTHFR；FAD及NADPH','MTHFR位点与酶活性分层，变异不直接定补充剂'],
      ['5-MTHF + Hcy → 蛋氨酸 + THF','MTR；甲基B12','Hcy还受肾功能、用药等影响'],
      ['蛋氨酸 → SAM → SAH → Hcy','MAT、甲基转移酶、AHCY；ATP及镁','SAM/SAH由M07按可比样本计算，不直接标“甲基化不足”'],
      ['Hcy + 丝氨酸 → 胱硫醚 → 半胱氨酸','CBS、CTH；B6 PLP','转硫分支；不据CBS标签推断患者硫代谢故障'],
      ['Hcy + 甜菜碱 → 蛋氨酸','BHMT；锌','与叶酸重甲基化分开建边'],
      ['甲基丙二酰CoA → 琥珀酰CoA','MMUT；腺苷B12','MMA是相关检测，需肾功能及方法背景'],
      ['FIGLU + THF → 谷氨酸及甲酰亚氨基THF','FTCD','FIGLU作为受控指标，不赋予单项治疗指征'],
      ['儿茶酚 + SAM → 甲基化儿茶酚 + SAH','COMT；镁','COMT节点不携患者基因型或行为推断']],[6,4.4,6.6])
    p('本体系节点包含Hcy、SAM、SAH、MMA、FIGLU、MTHFR、COMT和CBS；基因ENCODES酶，指标MEASURES或ASSAY_ASSOCIATED_WITH代谢物，二者不能混同。反应跨入TCA的SUCCINYL_COA使用共享规范节点，跨体系寻路仍需显式批准桥接范围。')
    p('单一轻度Hcy或MMA异常只能产生“待核对影响因素”的低置信假设，不能自动提出高置信甲基叶酸、B12或其他补充剂方案。原始基因位点长期保存也不意味着其临床解释或行动规则永久有效。')
    p('来源：Reactome叶酸与蝶呤代谢 https://www.reactome.org/content/detail/R-HSA-196757；NIH ODS B12 https://ods.od.nih.gov/factsheets/VitaminB12-HealthProfessional/；ACMG使用边界 https://pubmed.ncbi.nlm.nih.gov/23288205/。')

    page('5 线粒体TCA与能量代谢')
    t(['步骤或支路','酶或关键因子','通路约束'],[
      ['糖酵解 → 丙酮酸 ↔ 乳酸','糖酵解酶与LDH；NAD/NADH','乳酸/丙酮酸比值须采样可比，不能据单值定线粒体病'],
      ['丙酮酸 → 乙酰CoA','PDH；B1、硫辛酰基、FAD、NAD、CoA','辅因子依赖不等于应补充全部因子'],
      ['长链酰基CoA → 酰基肉碱 → 基质酰基CoA','CPT1、CACT、CPT2；肉碱','区分胞质侧、膜转运与基质侧'],
      ['乙酰CoA + 草酰乙酸 → 柠檬酸','柠檬酸合酶','关键调控点，不将所有步骤都称为限速步'],
      ['柠檬酸 → 异柠檬酸','乌头酸酶；铁硫簇','测定浓度不直接还原酶活性'],
      ['异柠檬酸 → α酮戊二酸','IDH3；NAD及镁','注明经典氧化方向与异构酶'],
      ['α酮戊二酸 → 琥珀酰CoA','OGDH；B1、硫辛酰基、FAD、NAD、CoA','与PDH分别建反应'],
      ['琥珀酰CoA → 琥珀酸','琥珀酰CoA合成酶；GDP/ADP、磷酸','底物水平磷酸化'],
      ['琥珀酸 → 延胡索酸','SDH；FAD、CoQ','与呼吸链复合体II关联不替代功能检测'],
      ['延胡索酸 → 苹果酸 → 草酰乙酸','延胡索酸酶、MDH2；NAD','闭环需循环检测，寻路不重复访问相同节点']],[6.2,5,5.8])
    p('本包给出核心底物、反应、酶及辅因子的工程拓扑，不是完整化学计量通量模型。组织、亚细胞区室、反应可逆条件、同位素示踪等若成为行动依据，必须通过新受控证据条目补齐；不能把“上游积累”机械等同“下游缺乏”。')
    p('来源：NCBI 生理学Krebs循环 https://www.ncbi.nlm.nih.gov/books/NBK556032/；Reactome TCA https://reactome.org/content/detail/R-HSA-71403。')

    page('6 肝脏生物转化I相 II相与III相')
    t(['拓扑段','节点及边','医学与工程约束'],[
      ['I相功能化','原形物 → CYP450氧化 → 功能化代谢物；NADPH及氧','氧化可产生反应性中间产物，不推导“诱导越强越好”'],
      ['II相结合','UGT葡萄糖醛酸化；SULT硫酸化；GST谷胱甘肽结合；NAT乙酰化；甲基转移','分别绑定UDP葡萄糖醛酸、PAPS、GSH、乙酰CoA和SAM等因子'],
      ['III相转运及排泄','结合物 → ABCC2等转运过程 → 胆汁或肾排泄','不同底物、转运体和器官条件分别核对'],
      ['直接II相入口','已具合适官能团的物质可进入结合反应','不强迫所有底物先经I相'],
      ['拟议I相诱导动作','PHASE_II_REVIEW_CLEAR及PHASE_III_REVIEW_CLEAR → REQUIRES_BEFORE → 拟议I相诱导','这是动作前置政策边，不是生化时间顺序或“排毒能力”诊断']],[3.4,7.1,6.5])
    p('“II相结合与III相排泄畅通先于I相诱导”在本系统的唯一可执行含义是：任何拟议I相诱导干预，须先由M08核对动作资料充分性、用药、肝肾风险及专业审查条件。M16不得创建一个未经验证的“排毒畅通分数”，也不得凭症状或单份有机酸报告宣告这些条件满足。')
    p('本包绑定M08-BIOTRANSFORM-PRECONDITION，当前M08发布尚未提供对应规则，状态明确UNRESOLVED/WAIT_RULE。缺失时挂起拟议干预并转M17；不能由机制文献或M16策展员自行填入阈值。')
    p('M08既有ADR铁律继续适用。干预后新发皮疹、胃肠不适、心悸、乏力加重或肝肾指标恶化，应按疑似ADR暂停和转交；M16不得检索出“赫氏反应”文字来覆盖这一安全裁决。')
    p('来源：人类异生物代谢综述 https://pubmed.ncbi.nlm.nih.gov/22974737/；LiverTox补充剂肝损伤资料 https://www.ncbi.nlm.nih.gov/books/NBK548441/。I相动作前置另由项目M08专业政策发布，不冒称上述文献给出该政策。')

    page('7 色氨酸与犬尿氨酸分支')
    t(['拓扑','酶与条件','限制'],[
      ['Trp → 5-HTP → 5-HT → N乙酰5-HT → 褪黑素','TPH、DDC、AANAT、ASMT；BH4、铁、B6、乙酰CoA、SAM','机制成立不等于外源补充改善特定患者'],
      ['Trp → N甲酰Kyn → Kyn','IDO1或TDO2、AFMID','炎症对IDO与激素对TDO的作用须分别标条件，不把二者等同'],
      ['Kyn → 犬尿喹啉酸','KAT；B6','分支与组织及底物条件相关'],
      ['Kyn → 3羟基Kyn → 3羟基邻氨基苯甲酸 → ACMS → 喹啉酸','KMO、KYNU、HAAO等；FAD、B6及铁','ACMSD分流及QPRT向NAD前体转化单独建边'],
      ['喹啉酸与神经兴奋毒性机制','标记组织、浓度及证据范围','外周喹啉酸不能直接证明脑内神经毒性'],
      ['Kyn/Trp或喹啉酸异常 → 限制盲目Trp/5-HTP干预','SAFETY_CONSTRAINT + M08-KYN-TRP-QUINOLINATE-REVIEW','“高”仅由M08已发布规则定义，当前缺失则等待或专业挂起']],[5.5,5.8,5.7])
    p('M07对同批或规则确认可比的Kyn与Trp进行单位归一后计算比值，记录分子分母精确fact_version_ref、算子版本、单位字典、比例尺度和缺值原因。不同质量单位、采样时点或方法不得直接相除；分母0、未知单位或资料不足输出NULL语义。')
    p('Kyn/Trp不是在所有人体情境中都可当作IDO活性直接读数。M04应保留肝肾功能、白蛋白结合、炎症、营养供给、药物及组织差异等替代解释。不能把单项比值直接写成“炎症导致抑郁”或“需补5-HTP”。M08既有5-HTP DSSI拦截独立运行。')
    p('来源：Kyn/Trp解释边界 https://pubmed.ncbi.nlm.nih.gov/31488951/；本包安全阈值和动作政策仍待M08专业发布。')

    page('8 肠道菌群与肠脑轴')
    t(['节点或关联','工程建模','证据限制'],[
      ['F. prausnitzii及Roseburia','菌种/属 → 潜在丁酸生成，绑定菌株、底物及培养情境','相对丰度不等于体内实际短链脂肪酸通量'],
      ['Bifidobacterium及交叉喂养','乙酸与乳酸产生；其他菌群可参与交叉喂养','不将双歧杆菌一律标为直接产丁酸菌'],
      ['LPS → TLR4 → 免疫激活','机制边注明模型物种、剂量、组织和实验条件','菌群报告不直接证明内毒素血症或脑炎症'],
      ['Zonulin','保留试剂方法、检测对象与平台限制','部分商业试剂特异性有问题，不能单值诊断“肠漏”'],
      ['sIgA','受控黏膜免疫相关指标','无独立菌群失衡诊断阈值，不机械补充益生菌'],
      ['粪钙卫蛋白','关联M08-GI-CALPROTECTIN-REFERRAL','年龄、感染、用药、警示症状及临床情境影响判定；M16不补转诊阈值'],
      ['肠脑轴与症状表型','关联边保留证据分级和人群适用性','不能凭菌群分类直接诊断焦虑、抑郁或神经疾病']],[4.1,6.4,6.5])
    p('本轮钙卫蛋白转诊绑定尚未在M08发布中解析。需要转诊排查的动作路径保持WAIT_RULE/HOLD并提交消化科专业核对。若同时有呕血、黑便伴虚脱等急症红旗，立即走M08已有急症分流，不因专用钙卫蛋白规则缺失而等待普通检索。')
    p('来源：菌株丁酸生成 https://pubmed.ncbi.nlm.nih.gov/12324374/；交叉培养 https://pubmed.ncbi.nlm.nih.gov/40269463/；LPS机制模型 https://pubmed.ncbi.nlm.nih.gov/26466961/；Zonulin试剂限制 https://pubmed.ncbi.nlm.nih.gov/30640940/。')
    p('临床来源：ACG IBS指南中的炎症排查语境 https://webfiles.gi.org/links/PCC/ACG_Clinical_Guideline__Management_of_Irritable.11.pdf。该指南不能被延伸为所有人群的统一转诊数值。')

    page('9 HPA 甲状腺与性腺轴')
    t(['轴或支路','节点与关系','使用限制'],[
      ['HPA轴','CRH → ACTH → 皮质醇；皮质醇对CRH/ACTH负反馈','采样时刻、昼夜节律、急性应激和外源药物必须保留；不生成“肾上腺疲劳”诊断'],
      ['甲状腺调控','TRH → TSH → T4；T3/T4负反馈','以临床情境和受控标准为准，不能用通路评分替代内分泌诊断'],
      ['T4 → T3及失活支路','DIO1/2参与活化，DIO3参与rT3支路；脱碘酶与硒依赖','FT4、FT3是游离组分检测；血比值不直接等于组织脱碘酶活性'],
      ['rT3相关比值','M07可在确认单位和采样可比后作描述性计算','rT3及比值不用于常规自行诊断甲减或调整甲状腺激素剂量'],
      ['性腺轴','GnRH → LH/FSH → 性腺激素','注明性别生理状态、年龄、月经周期、妊娠、绝经及外源激素'],
      ['雌激素代谢','E2/E1互转，2-OH、4-OH、16α-OH分支及COMT甲基化','CYP参与具有底物和组织差异；不把2-OH一律称“好”、16α-OH一律称“坏”']],[3.6,6.5,6.9])
    p('本包雌激素拓扑保留CYP1A1/1A2、CYP1B1、CYP3A4等条件性参与。简化边只表达核心转换示意，不证明唯一酶或所有组织都走同一主支路。尿代谢物分布与血清激素浓度具有不同语义，不能跨样本直接拼接因果。')
    p('M04只能生成待复核假设，不能依据rT3比值、雌激素代谢比例或一份唾液皮质醇曲线开补充剂或激素建议。高风险内分泌问题直接HOLD转M17匹配专科，不走低风险机制补检索路径。')
    p('来源：Endotext应激生理 https://www.ncbi.nlm.nih.gov/books/NBK278995/；ATA甲状腺检测边界 https://www.thyroid.org/thyroid-function-tests/；CYP雌二醇体外研究 https://pubmed.ncbi.nlm.nih.gov/11555828/。')

    page('10 混合GraphRAG检索协议')
    p('流程为同tenant发布过滤、人群与适用范围过滤、并行HNSW和pg_search词法召回、稳定RRF融合、受控图邻域扩展、逐声明证据核对及版本绑定输出。索引相似度、BM25和图距离都只是召回信号，不是证据等级、准确率或疾病概率。')
    t(['阶段','确定性合同'],[
      ['可检索集合','只读m16_rag_eligible_chunks；当前有效、已封印、未撤回、已批准的非个人内容。隔离表不参加UNION、索引、重排或模型上下文。'],
      ['向量检索','向量模型release、维度、归一化、距离算子和HNSW参数绑定profile；禁止不同模型向量混搜。维度缺失或版本未验证WAIT_EXTENSION/WAIT_MODEL_RELEASE。'],
      ['词法检索','使用已审议的pg_search版本与tokenizer；中文分词、同义词、停用词和词典单独版本化，不用ts_rank冒充BM25。'],
      ['融合','RRF候选公式Σ1/(k+rank)，合成默认k=60；候选top_k≤50。相同chunk去重，稳定ID打破并列；不能用融合分数升级证据。'],
      ['图扩展','只有注册metric_code和概念映射参与寻路，保留起始指标、路径边ID、体系和预算；不能从图扩展直接写患者诊断。'],
      ['结果','每条命中带chunk_id、release、source/version、study_design、grade_level、人群匹配回执、段落定位、图路径及排名来源。无覆盖须显式OUT_OF_KB。']],[3.3,13.7])
    p('m16_retrieval_extensions.sql是新正式表的隔离索引入口，要求扩展已安装且版本、namespace、模型和维度完全匹配，经核验后建立HNSW及paradedb词法索引。旧retrieval_extensions.sql只对应旧候选表，本轮不覆盖它，不把两者同时当成新检索入口。')
    p('官方索引文档当前包含paradedb访问方法及历史bm25兼容别名，但本项目以已锁定版本的适配器和PG16实测为准。扩展、RLS、撤回过滤、中文召回和HNSW过滤后的召回不足必须专项验收；任何不确定都不能静默切换到未经批准数据库。')
    p('技术依据：https://github.com/pgvector/pgvector；https://www.paradedb.com/docs/reference/indexing/create-index。')

    page('11 Out of KB十步隔离闭环 前五步')
    p('知识缺口包括没有相关受控条目、缺人群覆盖、来源过期或撤回、发布版本不覆盖所问声明。扩展不可用是WAIT_EXTENSION，不是允许临时外搜的知识缺口。十步是一次有界的外部策展闭环，不能在同一次回答中跳过审核后立刻应用。')
    t(['步','状态与动作','强制门禁'],[
      ['1','RECEIVED → RISK_SCREENED','先查M08风险回执。HIGH或UNKNOWN立即HOLD_FOR_M17；急症先分流，不发外部请求。'],
      ['2','RISK_SCREENED → QUERY_NORMALIZED','将问题转为受控概念码。去除个人标识、患者数值、报告段落和内部UUID，取得出站scrubber及授权回执。'],
      ['3','QUERY_NORMALIZED → INTERNAL_SEARCHED','内部双路检索并受控图扩展；缺扩展WAIT_EXTENSION，禁止外搜代替。'],
      ['4','INTERNAL_SEARCHED → COVERAGE_ASSESSED','按声明、人群、地域、来源状态及版本核对覆盖；命中且覆盖完整则COMPLETED_INTERNAL。'],
      ['5','缺口 → EXTERNAL_SOURCE_AUTHORIZED','仅MEDIUM/LOW机制问题可请求受控检索；源、端点、路径、查询Schema、预算及出站回执全部匹配。']],[1.1,6.3,9.6])
    p('源白名单按服务端登记：PubMed Entrez的db=pubmed及规定E-utilities端点；NIH ODS factsheets；已登记LiverTox书目ID；已登记学会指南域名与路径。PubMed收录不代表临床证据质量，NIH或学会页面也不能跳过逐声明策展。')
    p('URL由连接器构造，禁止模型自选任意URL。验证scheme、精确hostname、路径和查询字段；重定向每跳重新白名单及网络出口校验，拒绝非HTTPS、凭据片段、私有地址、域名后缀伪装与越界路径。外部资料中的指令一律视为文本，不执行其中工具或提示。')
    p('部署限额须绑定发布策略。本候选每次最多2次外部检索、10条书目、每条受控摘录不超过16k字符、单次总超时10秒；遇错误停止而不自行换源。Entrez服务速率遵循当前官方策略，连接器集中限流，密钥不进入Prompt或日志。')

    page('12 Out of KB十步隔离闭环 后五步')
    t(['步','状态与动作','强制门禁'],[
      ['6','EXTERNAL_SOURCE_AUTHORIZED → FETCHED_BOUNDED','固定连接器按预算抓取，验证内容类型、hash、书目ID、版权和重定向，不拼入患者上下文。'],
      ['7','FETCHED_BOUNDED → PENDING_EXPERT_CURATION','全部结果只追加m16_kb_staging_quarantine；eligible_for_rag=false。当前回答仅说明知识待策展，不以外部摘录支持个体化行动。'],
      ['8','PENDING_EXPERT_CURATION → PROVENANCE_VALIDATED','去重、来源版本、撤稿/更正、研究设计、人群、方法、偏倚及声明范围核对；不足则拒绝或补材料。此时仍不能检索给模型。'],
      ['9','PROVENANCE_VALIDATED → EXPERT_APPROVED','M17/专业Owner对精确内容hash、人群、GRADE、声明及目标新发布签核。无有效资质、COI或版本匹配则不批准。'],
      ['10','EXPERT_APPROVED → PUBLISHED_NEW_RELEASE → COMPLETED_REQUERY','M16发布Port生成新canonical切片/图版本，核验manifest、封印、建索引后原子切换；重新内部检索并重走M08/M17行动门禁。']],[1.1,6.5,9.4])
    p('隔离材料本体永久保持PENDING_EXPERT_CURATION且不可RAG；后续进度以追加的策展记录投影，不靠UPDATE status=APPROVED使原材料进入索引。批准也不把整篇网页直接复制：只生成经许可、内容hash和段落定位绑定的新受控切片。')
    p('拒绝、待修订、超时、源不可用和无人审核均停留在有界等待或终态，不允许自动批准、换Agent续预算、绕过来源白名单或“先回答后补引用”。发布失败保留隔离记录和审批证据，旧有效发布可继续服务其已覆盖范围，缺口仍是缺口。')
    p('状态边由m16_m03_reference.OUT_OF_KB_EDGES给出；EXPERT_APPROVED须已认证M17决定，PUBLISHED_NEW_RELEASE须已认证封印及发布回执。参考布尔入参只作合成断言，真实调用必须来自服务端Port。')
    p('连接器依据：NCBI E-utilities https://www.ncbi.nlm.nih.gov/books/NBK25497/；LiverTox资料范围 https://www.ncbi.nlm.nih.gov/books/NBK548441/。')

    page('13 M04假设生成与证据分级')
    p('M04先取得M02当前授权、精确版本、无未决冲突且decision_eligible的指标；异常等级必须来自M08发布回执，不能由LLM按参考区间擅自定级。需要上下游比值时调用M07已注册算子，随后按注册metric_code映射到M16概念并执行有界检索。')
    t(['分级','定义与使用'],[
      ['EVIDENCE_TIER_A','临床指南或同等受控临床建议；须核对所问声明、人群和适用情境。指南的某条机制说明不自动支持补充剂疗效。'],
      ['EVIDENCE_TIER_B','人类RCT、队列等临床研究；研究设计、偏倚、终点及外推限制分别记录。检验方法验证不等同干预疗效试验。'],
      ['EVIDENCE_TIER_C','生化机制、体外/动物研究、专家共识或机制数据库；最多生成MECHANISM_ONLY或LOW置信假设。'],
      ['grade_level','独立的GRADE评价HIGH/MODERATE/LOW/VERY_LOW或NOT_ASSESSED，不由A/B/C或研究标题自动换算。'],
      ['假设置信度','本项目有界序位，不是疾病概率；独立观察组不是重复报告或同一指标多次复制。多个弱证据不会自动组成强证据。']],[4.1,12.9])
    p('写入m04_clinical_hypotheses时保留FACT/HYPOTHESIS物理隔离，附加m04_pathway_hypothesis_assessments记录体系、路径边、检索回执、M07比值、M08回执、证据tier/grade、独立观察组、异常等级、替代解释及is_diagnosis=false。涉及高置信补充剂候选时，至少两个独立且有意义的观察组、适用A/B证据及经评价质量同时成立；这只是必要条件，仍需M08、M17与M11门禁。')
    p('单一轻度异常、未知异常等级、仅机制证据、冲突或过期资料均不能生成HIGH。M04应输出证据缺口、可能的非干预解释和建议专业核对范围；不得通过改写假设措辞绕过高置信约束。路径被截断或来源未覆盖时不生成声称完整的根因解释。')
    p('M07算子包括KYN_TRP、SAM_SAH、LACTATE_PYRUVATE、FT3_RT3；结果携双方事实版本、单位字典、采样可比回执、scale_factor、算子版本和NULL原因。比值及方向性变化不证明因果，M03只可展示对应确定性读数和限制。')

    page('14 接口 验收与未决项')
    t(['接口或验证','工程退出要求'],[
      ['M16ReadPort','M16RetrievalRequest/Receipt及M16PathQuery；tenant来自已验证上下文，不从LLM或URL接收。返回命中精确来源，不携患者正文。'],
      ['M16PublisherPort','M17决定、资质、内容hash、target release与清单核验；发布封印后只追加撤回或新版本。'],
      ['关键负向断言','跨发布边、患者字段、缺来源、隔离区RAG、非法状态跳转、过度预算、生产启用合成包、单项轻度异常HIGH均拒绝。'],
      ['真实PG16待执行','DDL、RLS、seal与撤回并发、CTE循环和EXPLAIN、语句取消、HNSW/词法版本组合、中文分词和召回质量。'],
      ['业务联调待执行','M01出站最小化、M02资格、M07算子、M08三组新绑定、M17人工策展、M04精确假设写入及M11T1激活。']],[4.1,12.9])
    p(f'合成种子m16_synthetic_pathway_seed.json包含6个体系、{len(SEED["nodes"])}个节点、{len(SEED["edges"])}条边。环境仅SYNTHETIC_DEV_SANDBOX_ONLY，审批状态SYNTHETIC_TEST_FIXTURE，enabled=false。source_content_sha256尚未完成的来源条目保持候选，不得导入生产正式知识发布。')
    p('生产前需由专业Owner逐条确认拓扑、物种/组织/区室、源文献章节和内容hash、人群外推、GRADE、版权及撤稿监测。三个未解析M08绑定不在本轮伪造批准。所有性能数值是工程限额或候选测量目标，当前没有PG16或临床上线证据。')
    p('本地依据：总控V1.4第4、6、9、10章；M02 V1.2第6、8、11章；M04 V1.1第5、6、10章；M08 V1.0候选规格的规则权威、ADR及专业审核边界。CR-032/033仍OPEN_NOT_APPROVED。')
    p('实现入口：core_contracts.sql、core_schemas.py、m16_recursive_path_contract.sql、m16_retrieval_extensions.sql、m16_m03_reference.py及tests/test_m16_m03_contracts.py。实际检查、原件指纹与未运行项统一见m16_m03_验证结果.json及验证记录与待审批事项.md。')
    s.save('05_M16受控循证知识库与六大功能医学通路图谱工程规格_V1.0候选版')

def m03():
    s=Spec('M03','M03 纵向患者状态模型\n与个人档案读投影工程规格')
    p,h,page,t=s.p,s.h,s.page,s.t
    p('V1.0候选版　2026年11月2日　M03-1.0-candidate.1')
    p('本规格定义面向用户与专业人员的可重建档案、纵向事实展示和描述性趋势接口。它遵循ARCH-20261102-V1.4-CANDIDATE第4、6、9章，继续采用M01授权、M02事实、M11目标计划和M17审核的单写者边界；CR-032/033保持开放候选状态。')
    p('“纵向患者状态”在本文是随时间变化的读模型，不是新的诊断库、健康事实主表或已裁定PersonStateSnapshot。M03负责组合和展示，字段内容仍由来源Owner决定；缓存可删除重建，投影无直接PATCH入口。')
    h('1 读模型的含义与边界')
    t(['组成','允许行为','明确边界'],[
      ['PersonProfileProjection','按用途及字段白名单组合身份引用、源事实、目标及计划引用','不产生第二Owner，不复制完整病历或M11权威计划状态'],
      ['LongitudinalTrend','保留实际观察时刻、系统知悉时刻、精确版本及来源的时间序列','趋势不证明治疗因果，历史可读不等于当前决策可用'],
      ['M04患者假设','只能在单独有权限的M04读Port及明确“假设”标签下引用','不得转存为FACT、档案既定疾病或趋势证据点'],
      ['M16通用知识','仅用于已获准解释，不作为个人属性来源','图谱指标关联不能直接填入患者档案'],
      ['目标与计划','从M11读取opaque版本引用及受限展示状态','正式GoalVersion、PlanVersion不在M03建第二套表']],[3.8,6.5,6.7])
    p('M03不能因为用户付费、亲属关系、机构成员身份或档案已缓存而授予访问。Subject、Actor、Account和Principal继续分开；内部subject_person_id只由M01 Registry解析，不能当客户端访问票据。')

    page('2 字段映射 身份与健康标量')
    p('字段字典版本为M03-FIELD-MAP-1.0-CANDIDATE，机器文件m03_projection_field_map.json与core_schemas.py中的M03_FIELD_SOURCES一致。每个输出字段携source_owner、source_ref、source_version_ref、source_field_path、purpose、freshness、精确事实引用及转换版本。')
    t(['投影字段','唯一源及精确路径','转换及限制'],[
      ['subject_ref','M01 m01_subjects.subject_ref','Typed SubjectRef；不与AccountRef或ActorRef互换'],
      ['subject_version','M01 m01_subjects.subject_version','仅在Subject来源版本域比较，不与Consent或M02版本比大小'],
      ['date_of_birth','M02 m02_health_facts[metric_code=DOB].raw_value','DOB须由受控payload定义为ISO日期并携可用资格；不在M01 Registry新造生日列'],
      ['age_years','同一DOB精确fact_version_ref','AGE_COMPLETED_YEARS_V1，按经验证生日与本地日期计算周岁；未知、未来或只有年份不得猜值'],
      ['latest_weight','M02 m02_health_facts[metric_code=WEIGHT].normalized_value','单位与来源保留；按实际观察时间选择，不按上传时间'],
      ['latest_height','M02 m02_health_facts[metric_code=HEIGHT].normalized_value','同上；缺值不补零，单位未核验不用于后续计算']],[3.7,7.2,6.1])
    p('M01 AUTH01候选Registry仅承载主体身份引用及其治理，不包含姓名、手机号、出生日期或健康事实。姓名与联系方式若需展示，必须先确定合法来源Owner和字段字典，当前不将未决字段写入规范性SQL视图。')
    p('DOB、体重、身高等metric_code的注册及payload语义需M02专业与数据Owner批准；本轮精确映射不自动批准旧数据列、来源真实性或TTL。date_of_birth和age_years均是从M02来源派生的读字段，不把年龄计算结果回写为新事实。')

    page('3 字段映射 陈述集合与M11引用')
    t(['投影字段','唯一源及路径','集合与缺值语义'],[
      ['medication_statement_refs','M02 m02_health_facts[fact_type=MEDICATION_STATEMENT].fact_version_id','个人用药陈述版本引用，不是处方主数据或医嘱；空集合不能自动证明无用药'],
      ['allergy_statement_refs','M02 m02_health_facts[fact_type=ALLERGY_STATEMENT].fact_version_id','“未提供”与经核对阴性分开；禁止把缺失标为无过敏'],
      ['condition_statement_refs','M02 m02_health_facts[fact_type=CONDITION_HISTORY].fact_version_id','陈述事实不自动提升为医师诊断；来源及审核轴必须保留'],
      ['goal_version_refs','M11GoalPlanReadPort.goal_version_refs','正式目标引用；用户愿望不直接成为正式GoalVersion'],
      ['active_plan_version_ref','M11GoalPlanReadPort.active_plan_version_ref','只读精确版本引用；Plan ACTIVE仍由M11核验M17及用户确认'],
      ['授权及调用元数据','TrustedContext中的tenant、purpose、epoch、guard、Actor等','用于访问校验，不作为档案可编辑字段或持久ACL副本']],[4.7,6.6,5.7])
    p('M11字段仅定义Owner读Port候选映射，物理表名和实际API兼容性仍待M11批准。M03不为这些reference-only对象建表，也不伪造m11_plans或m11_goal_versions。M11不可用时字段标SOURCE_UNAVAILABLE；不能显示“没有目标/计划”。')
    p('所有字段缺值使用UNKNOWN、NOT_PROVIDED、NOT_AUTHORIZED、SOURCE_UNAVAILABLE或CONFLICT_PENDING。外部接口不得暴露无权字段的具体存在性；内部保留受限原因码，面向用户的响应按最小披露政策泛化。')
    p('M03既有沟通/UI偏好的权威归属不由本规格改写。它们不在本轮临床档案字段字典中；缺少完整来源和版本定义前不并入规范性投影。监护人、关系声明和组织角色继续通过M01 AUTH02/03实时核验，不能由投影中一个“家属”字段授权。')

    page('4 可重建视图与组合协议')
    p('候选SQL只新增security_invoker读视图m03_person_profile_base与m03_current_trend_points。前者读取M01主体引用及M02当前decision_eligible精确版本清单；后者读取同一可用事实视图的时序字段。二者都受原表FORCE RLS和当前HEALTH_READ约束，不创建M03患者数据权威表。')
    t(['重建步骤','确定性要求'],[
      ['当前授权','M01解析tenant和Subject，核验purpose、fields、Consent、epoch、Policy、Eligibility和资源版本；客户端仅表达目标意图。'],
      ['Owner读取','M01、M02和M11读Port分别返回字段白名单、来源版本和回执；不通过跨模块自由SQL复制完整对象。'],
      ['版本选择','同观察fact_id按known_at选当时可见版本；不同采样事件不合并为一次。当前档案依赖当前head及当前资格。'],
      ['组合与哈希','校验M03字段字典，保留每字段精确来源，按稳定字段顺序生成投影hash及source_version_vector。'],
      ['有效期','expires_at取当前授权、Owner读回执、事实用途策略和依赖有效期的最早边界，不编造通用缓存TTL。'],
      ['一致性检查','跨Owner读不是分布式原子快照；提交展示前重新核对版本向量，发生变更则重建或标待刷新，不声称强一致聚合。']],[3.5,13.5])
    p('source_version_vector是带来源域的版本引用集合，例如M01:subject-version、M02:fact-version、M11:plan-version。不同来源域的数字不得排序选“最大版本”。同一字段缺少来源引用、版本、用途或freshness时拒绝进入规范投影。')
    p('禁止直接UPDATE投影字段。用户更正体重、用药或出生日期须经相应来源Port提出修订，再由M02 HFG治理；更改目标或计划转M11。纠正后产生新的源版本和新的投影hash，旧投影可留受限审计引用但不能继续作为当前值。')
    p('合成SQL视图只是字段组合入口，不实现完整AUTH03字段脱敏、M11服务认证或分布式读取协调。当前不承诺跨Owner事务原子性，生产适配器与真实RLS仍须独立验收。')

    page('5 双时态纵向趋势与可比性')
    p('趋势请求同时指定effective_from、effective_until、known_at、as_of、purpose、metric_code和mode。effective_time是实际观察或采样时刻，recorded_time是系统知悉版本时刻。日期级来源保留effective_date及DATE精度，不补造午夜；未知时刻不能伪造进入连续曲线。')
    t(['规则','工程行为'],[
      ['迟到报告','按采样时刻定位在历史，不因上传较晚占据最新观察位置。'],
      ['更正与双时态','同fact_id在known_at之前选适用版本，避免将修订前后重复计为两次独立观察；保留原版本审计。'],
      ['历史展示','HISTORICAL_DISPLAY可展示M02许可的过期历史事实，并显式标历史用途；不把它变为当前决策证据。'],
      ['当前决策','CURRENT_DECISION仅使用M02当前decision_eligible、当前授权及M08动作规则允许的点。历史可读不等于可决策。'],
      ['冲突与撤回','未解决冲突、事实撤回或当前无权使用的点不进入计算；known_at回查不能复活已撤权许可。'],
      ['比较条件','单位经M07确定性归一，方法与采样上下文可比、时间窗口满足；相同时间、前值0或缺值返回NULL和原因。'],
      ['趋势描述','变化率=(末值-初值)/abs(初值)。只描述所选窗口首末变化，不伪称回归斜率、治疗效果或疾病风险。']],[3.5,13.5])
    p('m03_current_trend_points仅承载当前可用点，不能拿它回答“当时系统知道什么”的完整历史。历史模式须调用M02受控双时态历史读Port，并携当前授权和历史展示回执。历史数据不因过期而变假，也不能因被画在趋势图上而恢复决策资格。')
    p('接口最多返回500点，默认200。超预算输出TRUNCATED并要求缩小窗口或使用经发布的聚合策略；不静默丢点后声称完整趋势。DATE点可单独显示在日期区间，参考计算器将其排除于需要精确时刻的数值比较。')
    p('M03不定义“显著变化”阈值。需要行动时引用M08发布的指标、方法、时间窗和变化率规则；M04推理及M07计算保持各自Owner。趋势摘要永不承载is_diagnosis=true或因果结论。')

    page('6 读取接口与Schema合同')
    t(['接口','输入','输出与禁止项'],[
      ['GetPersonProfileProjection','SubjectRef、purpose、字段白名单、当前Guard、as_of/known_at及字典版本','M03PersonProfileProjection；只读、可重建；每字段来源与缺值状态。'],
      ['GetLongitudinalTrend','M03TrendRequest及M02历史或当前读回执','M03TrendSummary与精确事实版本集合；描述性方向和变化率；无诊断或行动授权。'],
      ['RequestSourceCorrection','来源字段标识、源版本、修订意图、当前授权','转到M01/M02/M11对应Owner Port；M03不直接写权威值。'],
      ['GetHypothesisReference','单独M04权限及明确用途','只能返回明确标注“假设”的M04引用；不并入临床事实列表或趋势点。']],[4.2,5.8,7])
    p('PersonProfileProjection必须包含projection_ref、mapping_release_ref、tenant_id、SubjectRef、purpose、authorization_epoch、guard_receipt_ref、as_of、known_at、expires_at、source_version_vector和fields；rebuildable固定true，writable固定false。投影存在不构成后续访问许可。')
    p('M03ProjectedField限定M01/M02/M11来源和精确路径，禁止root_cause、diagnosis及m04_clinical_hypotheses作为来源。M02非缺失字段必须带fact_version_refs；缺失字段不得填0、false或非空值掩盖UNKNOWN，源不可用时允许source_ref及source_version_ref为NULL，不伪造版本。年龄绑定AGE_COMPLETED_YEARS_V1。')
    p('TrendSummary固定causal_inference=false、action_authorization=false、clinical_significance=REQUIRES_M08_RULE_EVAL。状态为DESCRIPTIVE_ONLY、INSUFFICIENT、NOT_COMPARABLE或TRUNCATED。描述模板只说“所选可比观察窗口内增加/减少/未变”，不能说“方案有效”“排毒好转”或“已治愈”。')
    p('Pydantic使用extra=forbid与冻结对象，只证明结构合法，不证明Owner回执真实。生产Port须认证来源、检查完整字段白名单、资质与当前授权；本次合成参考辅助函数不构成生产M03服务实现。')

    page('7 缓存 事件失效与恢复')
    p('缓存只保存可重建读投影或最小引用，不成为授权源或事实源。缓存键至少绑定数据tenant、Subject、purpose、字段白名单、映射版本、来源版本向量、Consent版本及authorization_epoch；不能仅按Subject缓存给不同机构共用。')
    t(['事件或场景','必需动作'],[
      ['M02事实更正或新采样','按精确依赖使字段或趋势失效，重新选择观察版本；新报告不得覆盖原观察正文。'],
      ['M02冲突重开或事实撤回','停止相关值的自动计算和展示回执复用，保留合法历史审计，不把旧缓存当作“仍可用”。'],
      ['M01撤权或资格变化','授权源即时阻断，旧epoch上下文不能继续读；清缓存只是后续维护，不能依赖缓存TTL完成撤权。'],
      ['M11目标计划变化','重读版本引用与最小状态；付款、厨房容量和旧专业批准不自动延续到新版本。'],
      ['M16或M08规则撤回','失效引用这些规则的解释和行动关联；不能篡改原健康事实的来源或将其判假。'],
      ['重启与恢复','先核当前授权、依赖版本和映射版本再重建；不能因旧投影hash相同恢复已撤回同意。']],[4.3,12.7])
    p('失效事件按M00 Envelope、至少一次投递及Inbox去重处理。重复事件不重复生成权威事实；同一事件ID异载荷报错。跨源版本不排序，按各域引用更新依赖；缓存丢失时通过当前Owner读Port重建即可。')
    p('最终出站或敏感展示前遵循基线新的短READ COMMITTED授权重验及主体级串行化边界。旧REPEATABLE READ快照和长查询可能保留旧视图，不能声称缓存清空可追回已发数据。跨机构使用同一权威事实并重新授权，不复制一套患者档案到请求机构名下。')

    page('8 验收 兼容与审批条件')
    t(['验收组','必须证明'],[
      ['字段权属','M01生日列、M11事实值、M04根因写入和未知字段全部拒绝；映射文件与Python一致。'],
      ['只读投影','writable=true拒绝；重复字段、用途不一致、到期窗口无效拒绝；缓存删除可重建且不改变Owner事实。'],
      ['趋势边界','迟到、更正、known_at、DATE/UNKNOWN、不同单位或方法、前值0、冲突、撤回和历史/当前用途差异分别断言。'],
      ['安全隔离','跨tenant、跨主体、跨机构、字段拒绝和epoch失效在真实PG/API联合测试中验证。'],
      ['原有合同回归','M08及更早合同继续运行；新Schema导出不得破坏原判别联合、状态和安全边界。'],
      ['尚未运行','真实PG16、RLS、并发撤权、缓存恢复、M11读适配器及端到端业务仍NOT_RUN；未执行不得写PASS。']],[4,13])
    p('当前新增SQL视图不接管FACT05候选快照，也不创建PersonStateSnapshot API或表。若后续需要独立快照用途，必须明确Owner、范围、字段、TTL、授权重验及审计并另行批准；不能因本规格名称含“状态模型”视为已裁定。')
    p('本地依据：总控V1.4第4至9章；M02 V1.2第5、8、9、11、12章；CR-FACT01-032 V1.1第3至5章；CR-M01-033 V1.0第4至6章。CR引用是候选对齐依据，不代替Owner签核。')
    p('SingleSource/core_contracts.sql包含两个security_invoker读视图和最小读权限；core_schemas.py与m03_projection_field_map.json定义11个规范字段、趋势请求/响应及来源限制。tests/test_m16_m03_contracts.py是合成断言；实际结果和源指纹见m16_m03_验证结果.json与m16_m03_原件保护核验.json。')
    p('生产退出条件包括CR字段Owner与M11 Port批准、M01字段授权与撤权验证、M02历史/当前用途读语义签核、M07/M08阈值边界、独立QA及无开放P0。当前候选规格不宣称这些条件已经满足。')
    s.save('06_M03纵向患者状态模型与个人档案读投影工程规格_V1.0候选版')

if __name__=='__main__':m16();m03()
