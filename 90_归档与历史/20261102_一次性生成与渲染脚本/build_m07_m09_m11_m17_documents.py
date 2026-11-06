"""Two reviewable engineering specifications; no original documents edited."""
from pathlib import Path
from docx.shared import Cm,Pt
from docx.oxml import OxmlElement
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'00_权威合同_SingleSource'))
from build_m16_m03_documents import Spec
from m07_m09_m11_m17_reference import PLAN_EDGES,REVIEW_EDGES
B=Path(__file__).resolve().parent

def mathrun(text):
    e=OxmlElement('m:r');pr=OxmlElement('w:rPr');sz=OxmlElement('w:sz');sz.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val','17');pr.append(sz);e.append(pr)
    t=OxmlElement('m:t');t.text=text;e.append(t);return e
def power(base,exponent):
    s=OxmlElement('m:sSup');e=OxmlElement('m:e');e.append(mathrun(base));sp=OxmlElement('m:sup');sp.append(mathrun(exponent));s.extend([e,sp]);return s
def native_egfr(cell):
    cell.text='r=Scr/k；f女性1.012，男性1。'
    p=cell.add_paragraph();p.paragraph_format.space_after=Pt(1);p.paragraph_format.line_spacing=1.05
    eq=OxmlElement('m:oMath');eq.append(mathrun('eGFR=142×'));eq.append(power('min(r,1)','α'));eq.append(mathrun('×'));eq.append(power('max(r,1)','−1.200'));p._p.append(eq)
    p=cell.add_paragraph();p.paragraph_format.space_after=Pt(1);p.paragraph_format.line_spacing=1.05
    eq=OxmlElement('m:oMath');eq.append(mathrun('×'));eq.append(power('0.9938','age'));eq.append(mathrun('×f'));p._p.append(eq)
    p=cell.add_paragraph('k女性0.7男性0.9；α女性−0.241男性−0.302；Scr mg/dL且IDMS溯源。')
    for p in cell.paragraphs:
        p.paragraph_format.line_spacing=1.05;p.paragraph_format.space_after=Pt(1)
        for r in p.runs:r.font.size=Pt(8.5)

def setup(module,title):
    s=Spec(module,title)
    sec=s.doc.sections[0];sec.page_width=Cm(21.59);sec.page_height=Cm(27.94)
    s.doc.styles['Normal'].font.size=Pt(11)
    s.doc.styles['Normal'].paragraph_format.line_spacing=1.12
    s.doc.styles['Normal'].paragraph_format.space_after=Pt(7)
    return s

def nutrition():
    s=setup('M07 M09','M07 确定性营养计算\n与 M09 多目标配餐运筹求解器\n工程规格')
    p,h,page,t=s.p,s.h,s.page,s.t
    p('V1.0候选版　2026年11月2日　M07-M09-1.0-candidate.1')
    p('供计算引擎、求解器、食品数据、M02、M04、M08、M11、M17及QA评审。唯一架构基线为ARCH-20261102-V1.4-CANDIDATE第4、9、10章；本规格沿用已交付M02 V1.2、M04 V1.1及M08、M16候选契约。目标是使每个营养数值可追溯、可独立复算，使不可行配餐保持失败，并使文字生成无法改变受控食材与克重。')
    p('当前交付属于S1未审批工程候选。代码包含Schema、PG16隔离表定义和有界合成参考函数；没有生产MILP或CP-SAT适配器，也没有生产医学策略。合成穷举只证明小型测试模型的行为，不构成真实求解器IIS、食品实测数据或临床批准。')
    h('1 模块权威与调用链')
    t(['模块','唯一责任及接口边界'],[
      ['M02','提供decision_eligible精确fact_version_id及资格回执；HFG决定DERIVED_VALUE是否成为事实。M07无HealthFact写权限。'],
      ['M07','拥有单位、营养总量、保留率、确定性派生算子和复算回执。数值计算不代替医学解释或安全阈值裁决。'],
      ['M08','拥有疾病及器官硬上限、特殊人群、过敏和DSSI黑名单、UL及资料前置条件；M07/M09只能引用精确规则版本。'],
      ['M09','拥有数学模型、候选解、约束溯源和不可行证据；不扩大M08允许范围，不写正式计划，不批准自己的解。'],
      ['M16与M04','M16提供已受控、适用的食材评分政策；M04拥有患者假设和内部TaskPlanVersion。评分与假设均非诊断事实。'],
      ['M11与M17','M11拥有正式计划及最终激活；M17独立验证数值、规则、文字和专业审核。技术PASS不等于已激活。']],[3.1,13.9])
    p('流程为M04草案 → M08资料与人群预检 → M07目标计算 → M08动作Pre-Gate → M09候选求解 → M07独立复算 → 受控文字与M17验证 → 正式计划闭环。正式PlanVersion创建后，M08与M17重新绑定该不可变版本；草案回执不能直接用于激活。')

    page('2 精确数值与版本化输入合同')
    p('权威API金额、克重和营养数值采用十进制字符串；Python用Decimal，数据库用NUMERIC(38,12)，比例采用NUMERIC(20,12)。拒绝float、NaN、Infinity和隐式字符串单位。运算上下文精度80位，最终输出12位小数ROUND_HALF_EVEN；采购毛重可向上取整，安全边界比较在输出舍入之前完成。')
    p('非整数幂如eGFR属于固定精度可复现近似，须锁定Decimal实现及算法版本，并以误差包络核对；不能宣称无限精确。测量误差、食品变异和体内反应差异独立于机器算术误差。跨语言一致性验收同时比较规范输入hash、算子发布、单位字典、舍入政策、输出值及误差界。')
    t(['输入或返回','规范'],[
      ['M07CalculationRequest','tenant/subject、operator及发布、fact_version_refs；operand_bindings逐参数绑定fact_version_id与单位；M02资格、M08适用性回执；单位字典、purpose、as_of、输入hash及舍入政策。'],
      ['M07CalculationReceipt','不可变UUID；输入/输出hash；算法版本；完整事实引用；PASS / WAIT_INPUT / WAIT_RULE / NOT_APPLICABLE / FAIL；数值、单位与reason_code。阻断状态不得携带可执行数值。'],
      ['事实读取','同租户同subject；检查当前head、撤回/纠正、冲突、资料TTL与用途；限定采样时间、空腹、标本、方法、人群。仅历史有效不等于本次decision_eligible。'],
      ['单位转换','受控字典发布定义维度、精确有理系数、偏移量和方法；量纲不符或缺换算政策则WAIT_INPUT。不得用通用系数猜测胰岛素pmol/L转换。'],
      ['重复请求','idempotency_key绑定规范输入hash；同key同hash回放原回执，同key异hash报冲突。回执引用不能替代当前授权和来源验真。']],[4.4,12.6])
    p('相同输入还必须包含同一输入排序、时间截点、算法与源数据版本，才能称确定性。同一医学概念但采样方法不同不得自动求比值；缺失结果不是0。负值派生结果如变化率可合法；食材数量及营养素总量必须非负。溢出、无来源、零分母和超出适用范围均显式阻断。')

    page('3 食材营养与功能分子属性')
    t(['表或模型','结构与约束'],[
      ['m07_catalog_releases','tenant/catalog_release_ref；来源提供者及版本；manifest；环境、审批、enabled默认false、有效期与批准引用。生产Port必须核验完整来源和发布清单。'],
      ['m07_food_nutrition_catalog','tenant/release/food_code/food_version复合主键；食材名称、RAW或COOKED状态；PER_100G_EDIBLE；edible_fraction；嘌呤、草酸mg/100g；FODMAP分级及测试份量；GI、可利用碳水、GL；植物化学物、过敏原及食物组标签；来源版本。'],
      ['m07_food_nutrients','同食材键+nutrient_code；单位、每100g含量、上下估计界；MEASURED / ESTIMATED / MISSING、缺失原因和来源。缺失含量必须NULL，不得补零。'],
      ['m07_cooking_profiles','烹饪方法、精确食材版本、出品率yield_cooked_over_raw_edible、保留率基准及来源；出品率>0，可大于1。'],
      ['m07_cook_retention_factors','每profile及nutrient_code的rho_cook和来源；当前TRUE_TOTAL_AMOUNT_LOSS_ONLY要求0≤rho≤1。没有特定营养素系数不得默认为1。']],[5.5,11.5])
    p('FODMAP分级必须同时注明测试份量、食材形态、品种、制备方式和来源适用性，UNKNOWN不能当LOW；多食材叠加负荷仍须M08政策。嘌呤、草酸及植物化学物标签只有成分语义，不自动构成治疗效果、吸收率或安全性承诺。相关限量来自M08。')
    p('GI注明葡萄糖100基准、可利用碳水和检测人群；GL=GI×同基准每份可利用碳水/100。不能将总碳水直接替代可利用碳水，也不把单食材GI加权结果当作混合餐实测GI。缺数据明确UNKNOWN或NULL，求解若依赖其安全边界则WAIT_INPUT。')
    p('营养素字典至少覆盖能量、蛋白、脂肪、可利用碳水、膳食纤维，钠/钾/钙/镁/磷/铁/锌/铜/锰/硒/碘及维生素A/D/E/K/C/B族。单位和化学形式须锁定，RAE、DFE、IU不可无政策混算；UL的总摄入或补充剂来源口径由M08定义。')
    p('来源中的份量、干/鲜重和生/熟重必须显式标准化。添油、加盐、糖、汤汁留弃和强化成分分别建BOM行。版权许可、区域食品编码与来源可信度属于发布Port必检项。')

    page('4 生熟出品率与营养素保留率')
    p('定义采购毛重G、生可食重R、熟可食重C，单位均为g；可食部比例e在(0,1]，出品率y=C/R>0，a为生食材每100g可食部营养素含量，rho为烹饪后该营养素总量的真实保留系数。')
    p('R=G×e；C=R×y；G=R/e。保留后营养素总量N=(R/100)×a×rho。若需要熟品每100g浓度，a_cooked=a×rho/y。总量N不能再乘y；出品率表示重量变化，不等于营养素损失。')
    t(['合成示例','独立复算期望'],[
      ['R=100g，e=0.8，y=0.5，a=100，rho=1','G=125g；C=50g；总量N=100；熟品每100g浓度200。禁止把总量算为50。'],
      ['R=100g，y=2.5，a=100，rho=0.5','C=250g；总量N=50；熟品每100g浓度20。吸水增加重量，不增加原有营养素。'],
      ['已发布COOKED实测食材','以熟可食重/100乘熟品含量；不得再次套用生品保留率。当前M09参考变量仅RAW，熟品须专门受控适配器。'],
      ['来源出现表观保留率>1','不得静默截成1或当真实损失系数录入；先核对分析变异、浓缩和配料迁移，另建受批准方法及新版本。']],[7,10])
    p('M07复算应从认证的食材快照和烹饪快照重新读取系数，不能只用SolverSolution声称的汇总值。匹配food_code、food_version、catalog_release_ref和profile，检查每种营养素单位及缺失项，并重新计算生重、熟重、毛重、成本和所有硬约束。')
    p('上下界估计独立保留：保守下界用于营养不足检查，保守上界用于UL或器官上限。缺关键边界不能用点估计伪装安全。输出舍入可能改变展示但不能把真实超限舍为合格；安全比较使用原始Decimal和发布的容差政策。允许的工程误差不得来自LLM，也不得覆盖M08临床边界。')

    page('5 确定性派生算子与适用性')
    t(['算子及签名','算法和必备输入'],[
      ['BMI(weight_kg,height_m)','BMI=w/h²；w、h>0，同人当前有效人体测量；儿童/孕期解释由M08/M17，不用成人BMI直接裁决。'],
      ['eGFR_CKD_EPI_2021_CR(age,Scr,sex_parameter)','142×min(Scr/k,1)^alpha×max(Scr/k,1)^(-1.200)×0.9938^age×女性1.012；k女性0.7男性0.9；alpha女性-0.241男性-0.302；Scr mg/dL且IDMS溯源。'],
      ['HOMA1_IR(glucose,insulin)','同空腹采样背景，glucose mmol/L×insulin µIU/mL/22.5；mg/dL形式除405须明确固定版本。非HOMA2，不内置临床诊断截点。'],
      ['RMR_MIFFLIN_1990_SIMPLIFIED(w,h,age,sex)','10w+6.25h−5age+s；w kg、h cm，s男性5、女性−161；锁定简化系数版本。输出静息代谢估计，不标成实测BMR。'],
      ['TDEE(rmr,activity_factor)','RMR×已发布活动系数；活动、适用人群及能量目标政策均须来源，不能从聊天描述猜系数。'],
      ['CHANGE_RATE(new,old)','(new−old)/abs(old)，dimensionless；若显示百分数另乘100且单位percent明确；old=0则WAIT_INPUT，不输出无穷大。'],
      ['METABOLITE_RATIO(a,b)','在同单位维度或已批准换算、样本/方法/时间可比较时a/b；分母0、不可比、缺来源阻断。'],
      ['DAILY_NUTRIENT_BOUNDS(facts,policy,M08)','按已发布参考人群、生命阶段、目标及医学审核参数计算[Lk,Uk]；与M08硬边界逐项取交集。没有政策WAIT_RULE。']],[6.1,10.9])
    p('eGFR仅在≥18岁且肌酐稳定、方法及适用性核准时使用；妊娠、急性肾损伤、非稳态或公式参数缺失均NOT_APPLICABLE或转专业判断。归一化mL/min/1.73m²不是自动给药清除率，也不能单次结果自动诊断慢性肾病。公式sex_parameter只读取获准来源，不能从姓名或LLM推断。')
    p('HOMA不适用于不满足空腹、外源胰岛素或方法未匹配的自动解释。儿童、孕产哺乳、严重器官异常等目标需M08专用政策；本模块不另设热量缺口、补充剂剂量、显著变化阈值或转诊阈值。')

    page('6 派生值提案与事实追溯链')
    p('M07DerivedValueProposal包含FACT / DERIVED_VALUE、metric_code、规范Decimal值与单位、calculation_receipt_ref、所有input_fact_version_refs、algorithm_release_ref、source_tier、提交Actor、有效时间政策、purpose、idempotency_key及expected_version。提出新值不会直接改变M02当前事实。')
    p('HFG依次校验当前授权、Schema、受控指标与单位、同subject的输入资格、算法适用性、计算输出hash、去重及乐观并发，再按M02规则写入新FactVersion。M07输出不能自升source_tier；优先级继承或派生来源等级必须由M02既有治理政策裁决。')
    t(['情形','必须发生的行为'],[
      ['输入被纠正、撤回或过期','标记依赖失效；重算形成新回执和新提案，不能覆盖旧结果或沿用旧签核。M11在执行前重验整个依赖向量。'],
      ['同一指标竞争事实','M02处理事实冲突及头版本。M07不能以更精确计算名义覆盖高可信来源，也不能把患者假设写成DERIVED_VALUE。'],
      ['结果为区间或向量','使用output_schema_ref与版本化output_payload；每个标量指标提案分别登记，不能把整个目标区间伪装成测量事实。'],
      ['M07独立复算','m07_recipe_recalculations引用solution_ref及solution_sha256、独立实现证据、目录快照、重算营养总量和断言；候选解本身保持不可变。']],[5.2,11.8])
    p('通路上下游比值只产生带适用性限定的数值，解释和患者特定假设属于M04。M16只提供通用知识；比值异常既不能变成确定诊断，也不能绕过M08的动作前置条件直接推荐补充剂。')
    p('生产独立性应由单独部署的验证路径和版本化公式测试向量证明，不能只把同一函数运行两遍就称独立验证。当前参考函数展示接口与断言行为，未证明服务级独立部署。')

    page('7 SolverRequest与约束快照')
    t(['字段组','必须绑定的信息'],[
      ['身份与版本','tenant/subject、request_ref、M04 task_plan_version_ref及草案candidate_plan_ref；当前epoch、as_of及dependency_valid_until；输入facts；M07目标回执、M08回执和安全约束hash。'],
      ['营养约束','每个constraint_id、day_index、nutrient_code、unit、lower/upper、可选preferred_value、Owner及source_receipt_ref；所有健康上下界均hard=true。'],
      ['食材候选','受控food+profile版本、批次、可用时间/失效时间、可用生可食克数、5g或10g步长、单格最大量、质量放行回执、每kg生可食部成本及币种。'],
      ['容器与餐次','container_layouts声明TWO_BY_TWO或MEAL_STRUCTURE等布局；slots精确day/meal/container/row/column、填充重量基准、范围、食物种类数、组标签、生产与食用时点。'],
      ['三餐比例','meal_share_constraints绑定餐次、日、营养素与单位、上下比例及政策回执。比例是明确硬约束，不能默认为固定早餐/午餐/晚餐比例。'],
      ['履约与成本','预算minor货币单位、共享批次可用量与保质期窗口；不得使用未认证库存。计划预算约束不等于购买或扣款授权。'],
      ['评分与求解配置','M16已发布适用评分、偏好权重、目标归一化版本、backend、require_iis、solver_profile_ref、固定seed、时间和规模预算。']],[4.1,12.9])
    p('2×2布局每个餐次必须显式列出四个格，格坐标不可重复，食物组、克重和容器容量均可独立约束。三餐结构可以使用三个餐次的独立slot；比例以日总量为分母，零日总量不产生合法比例。多个M08标签叠加时保留全部原始constraint_id，区间取交集，空交集直接不可行。')
    p('M09不得依赖调用方自填的安全hash来证明安全。求解Port须读取M08认证回执和黑名单，按同版本重建约束快照并验hash；认证的事实、目录、质量、库存及评分来源属于输入验真，不能用Schema验证替代。')

    page('8 MILP模型与硬约束方程')
    p('设d为日，m为餐，c为格，i为食材批次及烹饪版本；整数n_dmci≥0，生可食重x_dmci=step_i×n_dmci，step_i∈{5,10}。二元z_dmci表示是否选用，step_i×z≤x≤cap_i×z；cap必须来自明确上界，不使用无约束的大M。营养系数a_ik由M07以每g生可食部含量和保留率生成。')
    t(['约束','形式与核验'],[
      ['营养区间','L_dk≤Σ_mci a_ik×x_dmci≤U_dk。M07目标和M08疾病/UL上限分别建行，约束ID持续保留。'],
      ['保守不确定性','下界检查使用a_low，上界使用a_high；若目录只有缺失值，不能用0填补后求可行。'],
      ['每格容量与食物组','min_fill≤Σ_i x或Σ_i y_i×x≤max_fill；按slot指定生/熟基准；min_food_count≤Σ_i z≤max_food_count；组标签限定候选。'],
      ['黑名单与时间窗','过敏、禁忌/DSSI食材令x=0；只有available_from≤production_at≤consume_by<expires_at才允许进入该slot。'],
      ['批次与成本','同批次跨日跨格Σx≤可用量；Σ(x/1000×每kg成本)≤budget_minor。成本比较保留Decimal，不提前舍入少算。'],
      ['餐次营养比例','p_low×日总量≤餐次总量≤p_high×日总量；全部为线性式。区间数据使用保守包络或经验证相关系数模型。'],
      ['多样性与偏好','可选跨日重复次数和组覆盖作为发布的明确约束；任何新增硬约束同样有Owner、原因、输入和政策版本。']],[4.2,12.8])
    p('营养约束intake_basis固定为SOLVER_FOOD_ONLY_RESIDUALIZED。M07按M08总摄入及来源口径预留补充剂、其他餐食等已知摄入：食谱U=总U−其他摄入上界，食谱L=max(0,总L−其他摄入下界)。未知摄入不得当0；负剩余额度阻断。来源回执记录预留项及版本，防止重复扣减或遗漏UL。')
    p('不允许用连续小数克重修补整数模型。DSSI分时要求若餐次粒度不能表达则阻断；疾病上限、过敏、批次质量、失效及安全门禁均无松弛变量。')
    p('约束编译产物须包含模型hash、变量域、单位及缩放、每个命名约束的来源回执、所有上下界与黑名单。重建同一模型应得到相同规范序列；底层浮点MILP的数值容差不能作为超越安全边界的许可，最终均须M07精确复算。')

    page('9 多目标优先级与CP SAT缩放')
    p('先满足全部硬约束，再分层优化软目标。默认层次为营养偏好点偏差、预算内成本、用户偏好与M16受控食材评分、稳定编码排序；具体优先级和归一化系数必须来自objective_policy_ref。不同量纲的kcal、mg、g不能直接求和形成生产目标。')
    p('preferred_value仅在硬区间内设定。用s_plus、s_minus≥0表达N−preferred=s_plus−s_minus；输出这些目标偏差松弛量时必须标成SOFT_TARGET_DEVIATION，不能称安全违规容忍量。若某层未证明最优，应报告FEASIBLE_CANDIDATE及gap，不冒称OPTIMAL。')
    t(['适配器','必须实现'],[
      ['MILP','锁定供应商、版本、数值容差、线程、seed及时间预算，记录原始状态、best bound与gap；候选解进入M07复算。'],
      ['CP-SAT','整数模型，逐营养素锁定缩放因子；下界的供给系数向下、上界供给系数向上做保守缩放，目标L向上、U向下。预算成本按上界保守缩放；检查int64所有乘积及求和不溢出。'],
      ['保守缩放的假无解','只证明已声明的缩放整数模型；若保守舍入导致更窄可行域，按受控更高精度重新编译或专业返回，不把结论推广为现实绝无食谱。'],
      ['可复现性','相同规范输入、版本、单线程配置、seed与tie-break规则作为回放前提。墙钟超时或并行搜索可能产生不同候选，应如实记日志。'],
      ['M16路径加分','仅用经过适用性、证据及发布过滤的食品评分；单项异常或机制边不能自动变成治疗权重。分数再高也不能抵消任何硬约束。']],[4.4,12.6])
    p('当前有界穷举参考实现仅面向EXHAUSTIVE_SYNTHETIC_ONLY，必须显式synthetic_switch=true；超过组合上限返回UNKNOWN，无生产后端时WAIT_EXTENSION。其简单字典序评分只用于同单位小型夹具，不是生产目标政策或大规模性能证据。')

    page('10 不可行证明与失败协议')
    t(['返回及证据','可声称的结论'],[
      ['MILP_IIS','模型已证明不可行，完成IIS提取并验证不可约性。保存约束/变量上下界ID、原始artifact、模型hash和独立验证引用；不可约不等于约束数最少。'],
      ['CP_SAT_UNSAT_CORE','适配器为相关硬约束配置assumptions，返回充分不可满足核心。核心可能非最小且不可约性未证，不命名为IIS。require_iis=true时不能使用此适配器。'],
      ['EXHAUSTIVE_SYNTHETIC_CERTIFICATE','仅合成有限域全部枚举后的不可满足证据，范围固定DECLARED_INTEGER_MODEL_ONLY；不得以此替代真实MILP IIS或医学结论。'],
      ['UNKNOWN','超时、枚举上限或证明不完整；不得给INFEASIBLE，不得附伪IIS。可行性未知时不输出可执行食谱。'],
      ['WAIT_EXTENSION 或 WAIT_INPUT','后端或有效数据不足；无可执行lines。M08缺规则对应WAIT_RULE，由上游保持阻断。'],
      ['INFEASIBLE的处理','停止T1推进，向M04/M17返回精确冲突路径、约束ID与源版本。若要调整偏好或非安全约束，须获授权形成新请求；M08硬约束不可私放。']],[5.4,11.6])
    p('IIS验证需先确认该子系统不可行，再逐条删除约束或边界，证明删除任一成员后其余子系统可行；验证中超时则不可标irreducible_verified=true。求解器中断计算IIS时也不得冒称完整IIS。LP松弛IIS和完整MILP冲突证据需分别注明模型层级。')
    p('证据包含request_ref、模型hash、后端及版本、所有约束的Owner回执、原始状态、耗时、规模、时间/内存预算、删减验证结果及artifact_ref。冲突路径例如/constraints/RENAL_POTASSIUM_UPPER或/slots/D2_LUNCH_C4，不用“系统建议少吃一点”掩盖失败。')
    p('真实后端验收至少包括可行整数解、边界精度、共享批次、日期失效、四格结构、三餐比例、疾病上限冲突、assumption核心、IIS删减、超时UNKNOWN及解重放。当前交付记录均未把这些真实后端测试写成PASS。')

    page('11 SolverSolution与文字后置核验门')
    p('SolverSolution保存request_ref、solution_ref、model_sha256、solution_sha256、后端状态及候选状态；每行精确到day/meal/slot、食材及版本、批次、profile、生可食克数、熟可食克数与采购毛重。营养汇总按日与营养素单位记录；同时保存成本和软目标偏差。M07复算后的响应可为RECALCULATED_FEASIBLE，数据库保留独立复算回执，不修改原候选解。')
    t(['后置断言','失败路径及动作'],[
      ['M07_RECALC','重读权威目录与profile；复算食材、克重、熟重、毛重、成本、库存/日期、营养区间、餐次与格结构；差异FAIL，禁止写ACTIVE。'],
      ['POST_RENDER_MANIFEST','受保护清单锁定食材种类、克重、版本、BOM、批次及安全上限，并对规范JSON取hash。LLM不可直接写这些字段。'],
      ['受控文本输出','LLM只选受审烹饪模板/允许槽位；最终食材、数量与边界文本由可信渲染器生成。任意额外配料、单位或数值不能被完整解析验证时FAIL。'],
      ['篡改例','将10g改15g、更换食材、加盐、删除安全上限、把生重当熟重，或加自由文本均触发M07_M17_POST_RENDER_NUMERIC_GATE_FAIL。'],
      ['版本绑定','验证回执绑定同一PlanVersion、solution_sha256、目录/规则/模板发布与当前epoch。修改任何受保护内容均新建计划版本并重验。']],[4.6,12.4])
    p('自然语言关键词或数字提取无法保证捕捉“另加一勺”“换成西柚汁”等语义变更，因此不能作为放行依据。参考实现采用固定模板字符串与精确manifest核对，超出模板范围拒绝；生产若扩展自由度，必须使用类型化烹饪AST、封闭配料词典和完整语法覆盖证明。')
    p('M17技术验证必须具备独立Actor和独立验证实现证据，覆盖全部在范围内领域与动作；专业人员的意见不能覆盖技术FAIL或M08绝对禁忌。K1履约还要重新验证正式版本、BOM、权益、批次质量、有效期和无SAFETY_HOLD，详见08号规格。')

    page('12 数据库权限与运行事务')
    p('完整PG16结构位于core_contracts.sql的四模块增量块；所有新增表处于fm_v14。M07的8表、M09的6表、M11的11表及M17的6表合计31表，Owner按前缀登记ownership_registry.json。目录由M07发布角色写入，计算回执和复算由M07写入；M09只写请求、模型、解与证据。')
    p('新增表ENABLE及FORCE RLS；个人表按tenant/subject和用途scope隔离，读取HEALTH_READ、写入CALCULATE / SOLVE_MEAL / PLAN_WRITE / REVIEW_WRITE。所有内容与回执追加不可改；只有计划状态及工作项队列允许CAS更新。交叉模块外键包含tenant与subject，防止误绑他人事实或计划。')
    t(['事务或Port','必须落实的工程责任'],[
      ['计算与求解提交','认证上下文由服务端注入；先校验授权、来源、TTL及hash；同一事务写本模块对象、M00审计和Outbox；跨服务只发引用。'],
      ['M07独立复算','不能直接把求解器输出作为可信目录；签名/发布/撤回及批次真实性需Owner Port认证。Schema只验证形状和局部不变量。'],
      ['计划版本和最终激活','使用08号规格的主体锁、当前epoch、最新依赖、同版专业审批及C端确认；付款与生产产能不得影响ACTIVE资格。'],
      ['失败与回放','数值或约束变更新建请求/新hash；同key异hash冲突；执行未知结果用幂等查询和对账，不因重试放宽安全。']],[5,12])
    p('本轮不连接生产库、不安装扩展、不修改存量原文。迁移只允许命名fm_v14_synthetic_*的隔离数据库并开启既有候选开关；生产部署、食品目录发布与医学阈值批准为后续独立工程和专业评审事项。单机Python回归不能证明PG16 RLS、并发或外键已实际执行。')

    page('13 验收矩阵与主要来源')
    t(['验收组','应阻断的负向情形'],[
      ['数值与来源','float、非有限数、零分母、单位混用、不可比样本、缺适用性、失效事实、缺保留率、把缺失当0、出品率重复乘。'],
      ['求解','过敏黑名单、UL或器官边界冲突、步长不符、批次不足/失效、超预算、四格缺格、三餐比例不符、偏好抵消硬约束。'],
      ['证据与文字','超时伪无解、CP核心伪IIS、模型hash或目录被改、伪造汇总、食材/生熟克重/安全上限变更、额外自由配料。'],
      ['正式计划','旧版PASS、修改后沿用旧审批、不同epoch、领域/动作资质缺口、无当前监护资格、SAFETY_HOLD、付款冒充激活或生产许可。']],[4.3,12.7])
    p('复现入口：verify_m07_m09_m11_m17_delivery.py；tests/test_m07_m09_m11_m17_contracts.py；统一Schema由generate_contracts.py生成。当前运行计数和未执行项以m07_m09_m11_m17_验证结果.json为准。真实PG16及MILP/CP-SAT验收须补独立日志后才能改变NOT_RUN。')
    p('公式来源查核于2026年11月2日：NIDDK成人eGFR https://www.niddk.nih.gov/research-funding/research-programs/kidney-clinical-research-epidemiology/laboratory/glomerular-filtration-rate-equations/adults ；Mifflin 1990 https://pubmed.ncbi.nlm.nih.gov/2305711/ ；Oxford HOMA https://www.dtu.ox.ac.uk/Abstracts/DTU_MtgAbs033_Abstract.pdf 。')
    p('食品方法：USDA https://www.ars.usda.gov/ARSUserFiles/80400525/Articles/jfca10_102-114.pdf ；FAO https://www.fao.org/4/y4705e/y4705e23.htm 。生产目录须另审来源许可与适用性。')
    p('求解器：Gurobi不可行分析 https://docs.gurobi.com/projects/optimizer/en/current/features/infeasibility.html ；OR-Tools协议 https://github.com/google/or-tools/blob/stable/ortools/sat/cp_model.proto 及同库assumptions示例。部署锁定版本与许可，浮动stable文档不是发布版本。')
    for table in s.doc.tables:
        for row in table.rows:
            if row.cells[0].text.startswith('eGFR_CKD_EPI'):native_egfr(row.cells[1])
    s.save('07_M07确定性营养计算与M09多目标配餐运筹求解器工程规格_V1.0候选版')

def workflow():
    s=setup('M11 M17','M11 正式健康计划版本\n与 M17 专业审核双侧闭环\n工程规格')
    p,h,page,t=s.p,s.h,s.page,s.t
    p('V1.0候选版　2026年11月2日　M11-M17-1.0-candidate.1')
    p('供M04、M07、M08、M09、M11、M17、双侧应用、M00/M01及履约团队评审。对齐ARCH-20261102-V1.4-CANDIDATE第4、9、10章。本规格将草案、独立技术验证、机构端专业签核、用户或合法监护人确认和最终激活连接为同一不可变正式计划版本上的守卫链。')
    p('M11独占正式GoalVersion与HealthPlanVersion；M17独占TechVerificationReceipt、ReviewWorkItem及版本化ProfessionalReviewDecision。工作项关闭、用户付款、专业人员修改意见均不能直接变成ACTIVE。任何内容修改先创建新版本，再重走M07/M08/M17验证与双侧确认。')
    p('本轮用户已明确要求补齐M11/M17 Owner表，因此在隔离fm_v14增量加入物理表及契约；此前M03仅保留M11 Port引用的描述保留为阶段记录。原基线、原M03文档与字段映射文件不改写，CR-032/CR-033未批状态不改变。当前交付为S1工程候选，不代表生产服务已上线或医学签核已完成。')
    h('1 三类计划及两个审核对象')
    t(['对象','权威模块与用途'],[
      ['TaskPlanVersion','M04内部任务执行与推理草案；不构成正式健康计划，不直接供K1生产。'],
      ['GoalVersion','M11正式目标快照；引用用户GoalIntent及专业范围政策。变更目标创建新版本，M03只读展示。'],
      ['HealthPlanVersion','M11不可变正式计划内容、八域清单、目标版本、事实与规则依赖及可选配餐方案；生命周期状态单独维护。'],
      ['ReviewWorkItem','M17工作队列及分派状态，允许CAS更新；队列CLOSED不是专业批准结论。'],
      ['ProfessionalReviewDecision','M17追加式专业决定，明确版本、内容hash、资质、范围、独立性、有效期及修订关系；不覆写旧决定。']],[4.7,12.3])

    page('2 正式计划内容与八大领域')
    p('HealthPlanVersion包含tenant/subject、plan_id、plan_version_ref、version_no、parent_plan_version_ref、goal_version_ref、source_task_plan_version_ref、content_sha256、dependency_sha256、输入事实版本、规则发布、八域段、可选solver_solution_ref及created_at。创建初态固定DRAFT，不能由客户端指定ACTIVE。')
    t(['领域代码','计划段最低信息及适用边界'],[
      ['NUTRITION 营养','营养目标、食材/配餐/BOM引用、M07复算与M08边界；补充剂不越过前置资料或专业范围。'],
      ['GASTROINTESTINAL 胃肠','受控饮食/症状跟踪动作；红旗与转诊由M08裁决，不把机制假设写成胃肠诊断。'],
      ['SLEEP 睡眠','行为目标、监测和转诊边界；药物调整仅在合格医疗协作范围。'],
      ['EXERCISE 运动','强度、频率、禁忌与监测动作的受控引用；M08当前适用性检查。'],
      ['STRESS 压力','获准行为干预与升级路径；心理危机进入M08应急流程。'],
      ['REHABILITATION 康复','功能目标、风险与专科资质；不由LLM自定诊疗操作。'],
      ['MEDICAL_COLLABORATION 医疗协作','医师/药师转介、复诊与检查协作；不把转介当成已完成诊疗。'],
      ['LIFE_STAGE 生命阶段适配','儿童、孕产哺乳等M08人群标签叠加及合法监护资格、适配动作与角色要求。']],[6.1,10.9])
    p('每个领域必须显式IN_SCOPE或NOT_APPLICABLE。IN_SCOPE要求capability_contract_ref与action_refs；不适用需原因且不能隐藏动作。至少一个领域在范围内，不强迫给每位用户安排全部八域动作。尚无已注册能力或有效政策的领域保持WAIT_RULE/不适用，不由LLM填充可执行动作。')
    p('goal_content_snapshot_ref、plan_content_snapshot_ref和dependency_snapshot_ref指向M11管理的不可变规范JSON快照；发布Port验内容hash、保留期、租户访问及可回读性。content_sha256覆盖全部动作参数；dependency_sha256覆盖事实资格、算法/目录、M08发布及回执、M16、方案/BOM/模板版本，禁止遗漏剂量或克重。')

    page('3 M11与M17表结构及权限')
    t(['表组','关键键与限制'],[
      ['m11_goal_versions','tenant/goal_version_ref主键；goal_id/version_no唯一；subject、GoalIntent、目标内容hash、目标代码及专业范围政策。'],
      ['m11_plan_versions 与 domain_sections','计划ID/版本号唯一；同subject目标外键；同plan/subject父版本外键；八域段主键含domain_code；内容追加不可改。'],
      ['m11_plan_fact_dependencies','每个PlanVersion的精确fact_version_id；同tenant/subject事实外键。完整非事实依赖向量由认证Port存版本化内容artifact并验hash。'],
      ['m11_plan_states 与 state_events','每版本一行运行状态与state_version；CAS更新；每plan最多一个ACTIVE版本；状态事件追加。'],
      ['m11_plan_revision_links','旧版、新版及来源专业决定引用；每来源决定只创建一个修订版本，防重试重复创建。'],
      ['m11_user_confirmations 及 revocations','同版内容/依赖hash、专业批准集合及hash、签署Actor、监护资格引用、epoch、有效期；撤回另记追加事件。'],
      ['m11_plan_hold_events 及 activation_receipts','安全挂起/解除追加事件；激活回执引用同版技术、专业集合、用户确认、当前身份/来源重验及预期状态版本。'],
      ['m17_tech_verification_receipts','计划、hash、epoch、独立Actor、实现证据、领域覆盖、M07/M08回执、逐条断言、PASS/FAIL及有效期。'],
      ['m17_review_work_items 与 decisions','队列CAS、分派Actor及资质；决定含版本链、同版技术PASS、专业范围、资质、法域、COI、五种结论及修订提案。'],
      ['m17_credential_attestations 及 revocations','发行方验真、人员/机构/地域、角色、领域、动作范围及有效期；撤回追加。决定撤回另存m17_decision_revocations。']],[5.6,11.4])
    p('四模块完整DDL及复合外键只在SingleSource维护。全部新表FORCE RLS，按tenant/subject和HEALTH_READ、PLAN_WRITE、REVIEW_WRITE等scope隔离；M11不能写M17决定，M17不能修改M11内容。目录、回执、决定和内容版本追加不可改；队列及状态更新有身份不变与CAS触发器。')

    page('4 从草案到激活的完整状态机')
    t(['阶段','进入条件及后续动作'],[
      ['DRAFT → TECH_VERIFYING','M11验证M04草案范围，创建正式版本和八域清单；绑定正式版本重求M08，提交独立技术验证。'],
      ['TECH_VERIFYING → WAIT_PROFESSIONAL','M17所有必检断言PASS；否则TECH_FAILED或SAFETY_HOLD，不能排成可批准工作项。'],
      ['WAIT_PROFESSIONAL','M17建立工作项、匹配资格、B端人工决定；APPROVED集合齐备后进入WAIT_USER_CONFIRMATION；其余决定分流。'],
      ['WAIT_USER_CONFIRMATION → ACTIVE','C端同版确认完成；M11原子重验当前授权、全部依赖和安全状态、技术及专业决定有效性；写激活回执、CAS状态、审计和Outbox。'],
      ['ACTIVE后续','可转SAFETY_HOLD、SUPERSEDED、COMPLETED或CANCELLED；安全条件变化先停相关动作及履约，不能只隐藏界面。'],
      ['SAFETY_HOLD后续','解除须Owner有效证据；返回TECH_VERIFYING重新技术验证、专业审核和用户确认，禁止直接转ACTIVE。'],
      ['终止或需新版本','TECH_FAILED、REVISION_REQUIRED、RETURNED、REJECTED、CLINICAL_REFERRAL不原地改正文；修订创建新PlanVersion，旧版保留结果。']],[5.2,11.8])
    p('完整合法边集合由m07_m09_m11_m17_reference.py的PLAN_EDGES生成SQL状态触发器。状态更新携带expected_state_version，新版本号=旧号+1；重复请求仅回放既有结果，陈旧更新报STALE_VERSION，不合并两个并发审核意图。')
    p('每次正式内容或GoalVersion变化都新建版本；纯队列分派或进度变更可以CAS更新运行状态。替换已有ACTIVE版本需在同一主体锁内先将旧版SUPERSEDED，再激活新版，避免部分唯一索引冲突。若新版未通过，旧版是否可继续仅由其当前安全资格决定，不能把失败新版强行激活。')

    page('5 M17独立技术验证协议')
    p('TechVerificationReceipt绑定tenant/subject、同一PlanVersion、content_sha256、dependency_sha256与authorization_epoch。verifier_actor_ref与planner_actor_ref必须不同，需independent_validation_evidence_ref和implementation_release_ref；不同Actor字符串本身不能证明独立部署或算法独立性。')
    t(['必检断言','技术PASS的证据'],[
      ['VERIFIER_IDENTITY','验证者受认证且与规划者独立，运行部署和实现版本可追溯。'],
      ['OWNER_BOUNDARIES','M02事实、M04假设、M16通用知识、M11计划各归其Owner，无假设转事实或越权写入。'],
      ['AUTHORIZATION','当前用途、Actor/Subject/Guardian、组织关系、scope和epoch有效。'],
      ['DEPENDENCIES','事实资格、冲突、时效、目录、规则、知识及能力版本均与依赖向量一致且当前可用。'],
      ['M08_SAFETY','正式版本及各动作的M08完整评估；红旗、ADR、特殊人群、DSSI、UL和Evidence Sufficiency均无阻断。'],
      ['DOMAIN_COVERAGE 与 DOMAIN_ACTION_SCOPE','全部IN_SCOPE领域和受控动作有对应验证器、专业角色及适用能力。未覆盖不能伪作NOT_APPLICABLE。'],
      ['M07_RECALC 与 POST_RENDER_MANIFEST','有配餐方案时必须存在同solution/hash的M07独立PASS；食材/生熟克重/BOM/上限与渲染清单完全一致。']],[6.4,10.6])
    p('assertions逐项包含assertion_code、PASS/FAIL/NOT_APPLICABLE、policy_release_ref、reason_code及精确blocking_path。总FAIL至少有一条带路径的FAIL；总PASS要求所有必检项PASS且无隐藏FAIL。技术PASS有效期不得超过任何依赖、M08规则、授权或实现有效期。')
    p('技术FAIL不能被专业批准覆盖。LLM不能修改回执、审批结论或阻断路径，也不能自签独立验证。当前代码仅有合同检查和合成函数，不构成真正独立服务运行证据；该限制写入验证记录。')

    page('6 B端工作项分派与资质守卫')
    p('技术PASS后M17创建ReviewWorkItem，记录plan_version_ref、tech_verification_receipt_ref、required_roles、domain_scope、requesting_organization_ref。队列状态为QUEUED、ASSIGNED、IN_REVIEW、WAITING_FOR_INFO、PAUSED、CLOSED、CANCELLED，状态版本CAS递增。工作项固定绑定计划和技术回执，重新验证后建立新工作项，不换绑旧记录。')
    t(['资格维度','分派及决定时都必须检查'],[
      ['认证与组织','B端当前人员身份、机构成员关系、工作项分派关系、用途及授权scope；平台运维角色不等于医疗审核资质。'],
      ['专业角色','M08全部人群叠加要求与领域要求取并集，按AND覆盖；儿科、产科、医师、药师、营养师等角色须与当地合法资格一致。单人可覆盖多角色需逐项有效证明。'],
      ['领域与动作','domain_scope和action_scope_codes须覆盖计划对应段；具营养师资质不自动获药物调整或专科诊疗权限。'],
      ['地域与期限','jurisdiction、适用机构、执业范围、有效期和实时撤回核对；资质过期或跨地域不适用不能继续批准。'],
      ['独立性与利益冲突','专业审核者不同于该版技术验证者和规划者；COI清除、必要的回避和第二审规则由专业范围政策定义。'],
      ['发行方验真','credential attestation必须由认证Port核验注册机构或可信发行方，保存验真回执。SQL存在一行“医师”字符串不构成资质。']],[4.5,12.5])
    p('复杂慢病、严重肝肾异常或多重用药等多个标签可要求多名专业人员，全部所需角色、领域和动作覆盖齐备后才构成批准集合。每名人员仅能批准其范围，未覆盖部分仍WAIT_PROFESSIONAL。M08绝对禁忌与EMERGENCY_REDIRECT没有人工“强制通过”入口。')
    p('IN_REVIEW阶段才允许当前分派者提交决定；工作项锁串行分配decision_version，必须引用上一版supersedes_decision_ref。后续撤回或较新决定使旧批准失效。队列关闭只表示办理完成，不自动更新M11为ACTIVE。')

    page('7 五种专业决定及修改后批准')
    t(['决定','M11必须采取的行为'],[
      ['APPROVED','只批准指定PlanVersion、hash、依赖和epoch及范围；无amendment。批准集合覆盖齐备且均当前有效后进入WAIT_USER_CONFIRMATION。'],
      ['MODIFIED_AND_APPROVED','对修订提案的专业意向认可；必须有amendment_proposal_ref。旧版进入REVISION_REQUIRED，禁止直接激活，也不能把此决定等价映射为APPROVED。'],
      ['RETURNED','旧版RETURNED并记录资料或修订原因；补资料/改正文后创建新版本，重新验证和分派，不覆盖旧决定。'],
      ['REJECTED','旧版REJECTED；不进入用户确认和激活。后续重新申请依政策创建新版本与独立评估。'],
      ['CLINICAL_REFERRAL','旧版CLINICAL_REFERRAL；停止相关平台干预，进入医疗转介闭环；转诊完成不自动恢复旧计划。']],[5.7,11.3])
    p('修改后批准示例：V1的晚餐食材或克重被专业人员调整。M17保存对V1的MODIFIED_AND_APPROVED及修订提案；M11创建V2，parent=V1，revision_link引用该决定。V2重新经过M07数值计算/复算、M08全部动作评估、M17独立技术验证，再建立V2工作项并获得明确APPROVED。最后C端查看并确认V2，M11才可能激活V2。')
    p('旧V1的技术PASS、专业意向和用户确认不能复制到V2。即使只改一个克数或安全文字，也属于受保护内容变更。专业人员不得在B端直接UPDATE计划内容；其编辑保存为修订提案，只有M11创建新版本。')
    p('与现有M08ReviewAttestation适配：当前M17 APPROVED经同版、范围和资质验真后映射APPROVED；MODIFIED_AND_APPROVED及RETURNED映射NEEDS_REVISION；REJECTED映射REJECTED；CLINICAL_REFERRAL映射REFERRED。适配Port不得丢失版本、角色、有效期或修订语义，不改M08原始合同。')

    page('8 C端同版确认与合法监护人')
    p('C端展示经批准的同一版本、目标、八域适用范围、食材/克重或动作清单、风险与限制、专业审核范围及版本摘要。确认请求包含plan_version_ref、content_sha256、dependency_sha256、approved_decision_refs、批准集合hash、authorization_epoch和幂等键；服务端重新读取当前版本，不信任客户端状态字段。')
    t(['签署或变更','确认规则'],[
      ['本人确认','Actor通过M01认证，与目标Subject合法关联；当下具备该范围同意资格。身份不从患者名称或手机号文本推断。'],
      ['合法监护人或代表','signer_kind=LEGAL_REPRESENTATIVE且必须有代表资格回执；M01核验监护关系、范围、有效期及必要共同同意。M11不建立第二套监护权威。'],
      ['未成年人','年龄与资格按当前M01/M02权威来源及法域政策判断；不能简单以“家长账号”或单次历史授权放行。'],
      ['批准变更或失效','确认所见批准集合与激活时集合完全一致；新增决定、撤回、过期、资质失效或内容改变均重新展示确认。'],
      ['撤回同意','M01推进authorization_epoch并执行撤回屏障；已签旧epoch确认失效。计划历史保留，新增执行与生产停止，按Owner事件传播。']],[5,12])
    p('professional_approval_set_sha256对排序去重的决定UUID集合采用规范JSON取hash；数据库同时存精确数组并核对集合，认证Port重算hash。确认只是用户接受该版，不代替M08技术安全或专业审批；支付、订单、优惠权益选择不构成医疗计划确认。')
    p('身份和监护权、资质及外部撤回变化可能发生在确认之后，因此激活前必须再次验真。过期确认或不一致不能自动续期；相关证据有效期以最早到期依赖为限。')

    page('9 最终激活原子守卫')
    p('M11 ActivationPort运行READ COMMITTED短事务，获得与M01撤回协议相同的tenant/subject advisory事务锁；锁后用新语句读取当前epoch和有效scope，锁定计划状态并核对expected_state_version。所有影响安全和授权的本地写入均须遵守相同主体锁协议，禁止只给激活路径加锁。外部Owner提供短期有效、可重验的认证证据。')
    t(['核验顺序','失败时结果'],[
      ['1 版本及身份','同tenant/subject、WAIT_USER_CONFIRMATION、内容/依赖hash相同；当前Actor、监护资格、用途、epoch有效，否则HOLD或授权拒绝。'],
      ['2 依赖与安全','所有M02事实仍decision_eligible、无冲突；目录/算法/知识/能力完整向量当前；M08评估同版同epoch且production_usable，规则正式批准、enabled、封印、未撤回且有效；无当前SAFETY_HOLD。'],
      ['3 技术回执','同版本/hash/依赖/epoch、未过期PASS、必检断言齐备、领域全覆盖；配餐有同solution的M07 PASS及文字清单PASS。'],
      ['4 专业集合','最新未撤回的APPROVED；同版本/技术/hash/epoch；资质、COI、地域、机构、角色、领域和动作范围当下有效；无缺口或重复引用。'],
      ['5 用户确认','同版本/hash/依赖/epoch及精确批准集合、未过期未撤回；身份与监护资格刚重验。'],
      ['6 原子提交','写activation_receipt、CAS ACTIVE、状态事件、M00审计与Outbox同事务提交；任一失败整体回滚，不留下部分激活。']],[4.1,12.9])
    p('m11_activation_guard触发器实现可在本地表判断的版本、epoch、事实、M08正式发布、技术、专业及确认约束。activation_receipt记录pg_current_xact_id；状态触发器要求同事务ID，阻止先保存回执、稍后重用激活。DB触发器不能证明外部签名、当前机构关系或完整远端依赖；这些是ActivationPort必检责任，尚未实现和集成验收。')
    p('不把custom GUC或opaque receipt字符串当作认证。完整激活事务还必须写M00审计/Outbox；当前DDL没有替应用实现整套Unit of Work，不能仅凭INSERT成功宣称端到端闭环。')

    page('10 安全挂起与重新审核')
    p('M08急症红旗、疑似ADR、规则撤回、事实冲突/过期、资质或同意撤回均可使既有计划失去执行资格。M11追加SAFETY_HOLD事件，明确hold_ref、来源Owner回执、受影响动作和原因，推进计划运行状态并通知M17与履约Owner。执行Port在每次副作用前重验，不能只依赖异步通知。')
    p('同一hold_ref的event_version串行递增；清除只能引用有权限的源Owner解除回执，不能由客服、LLM或付款回调清除。多个hold叠加时全部解除才允许重新审核。m11_plan_hold_events只保存计划对Owner安全事件的执行记录，不成为第二个医学规则来源。')
    t(['变化','重新推进要求'],[
      ['内容未变但安全资料更新','重新计算依赖向量；若内容引用的依赖hash变化，创建新正式版本；不在旧版原地替换事实。'],
      ['M08 HOLD或疑似ADR','立即暂停相关干预及生产，转M17；不能使用“正常排毒反应”继续执行。严重或急症遵守M08跳转。'],
      ['资质撤回或更高版决定','旧APPROVED失效；重新匹配当前资格并形成同版新技术/专业证据；如依赖或内容变化则新建版本。'],
      ['授权撤回后恢复','必须获得新授权与epoch；重走技术、专业和用户确认，不能恢复旧epoch回执。'],
      ['计划完成或取消','历史版本与决定保持可审计；后续执行拒绝。新目标形成新版本/计划，不将终态悄悄改回ACTIVE。']],[5.3,11.7])
    p('本地M01撤回、hold/解除、决定或资质撤回及激活需统一锁顺序：主体事务锁 → 当前计划状态行 → 工作项等从对象。跨Owner远端变化使用版本或短期令牌重验；不能在持有数据库事务锁时等待人工审核或长时间网络调用。外部失联时HOLD，不能把缓存可用当成当前批准。')

    page('11 K1净菜及履约生产前置守卫')
    p('ACTIVE表示正式健康计划已通过当前激活条件，生产许可由履约Owner独立裁决。K1每次生产排程和实际投料前读取当前正式版本，核对K1ProductionGuardEvidence；即使用户已付款，也必须全部通过以下守卫。该合同只引用履约权威，不在M11新建库存、权益或产能权威表。')
    t(['守卫','精确绑定'],[
      ['计划与安全','plan_version_ref/content_sha256仍为当前ACTIVE；当前epoch有效；无计划或动作SAFETY_HOLD，M08当前允许生产相关干预。'],
      ['权益和预留','独立entitlement_receipt_ref有效，reservation_ref匹配客户、产品、日期、数量和产能；支付成功不是权益有效或产能已锁定。'],
      ['BOM与数值','bom_version_ref逐食材、格、餐、生熟克重及辅料匹配solver_solution_sha256与M07复算版本，禁止工厂临时换料。'],
      ['批次质量','所有batch_quality_receipt_refs当前放行、未召回，来源与批次身份一致；库存与预留量足够。'],
      ['有效期与物流','expiry_check_receipt_ref覆盖生产、配送和预计食用窗口、冷链及产品期限；到期不等于尚有一天可生产。'],
      ['幂等执行','production_idempotency_key、有效期和当前检查时点；同key异BOM拒绝，未知投料结果先查询/对账，不盲目重投。']],[4.5,12.5])
    p('任一失败输出具体阻断路径，维持生产HOLD并回到相应Owner处理。用户修改菜品、工厂替料或BOM变化导致受保护内容改变时，M09/M07/M08/M17/M11重走新版闭环；不能以订单已付款要求放宽营养硬约束。')
    p('订单取消、退款或权益补偿由其Owner处理，不反向篡改健康安全结论。审核日志、PlanVersion与生产实际批次/BOM须可关联审计，但只通过不可变引用关联。')

    page('12 API验收与既有投影兼容')
    t(['命令或读Port','Owner合同与原子性'],[
      ['CreateGoalVersion / CreatePlanVersion','M11；幂等key、expected_version、完整内容与依赖hash；主体锁分配版本号，DRAFT+八域清单+状态事件同事务。'],
      ['VerifyPlan / IssueTechReceipt','M17；独立认证运行和必检断言；不可变回执，同版FAIL阻断后续。'],
      ['CreateWorkItem / Assign / SubmitDecision','M17；CAS队列与决定版本；当前分派、资格、范围、COI和法域重验；决定事件+审计+Outbox。'],
      ['ApplyAmendment','M11；旧决定及修订提案→新版本；parent和revision_link与来源决定精确匹配；新技术及专业工作项。'],
      ['ConfirmPlan / ActivatePlan','M11；前者仅记录同版接受，后者执行第9章完整事务；同key同内容回放，异内容冲突。'],
      ['PersonProfileProjection读取','M03继续通过M11 Port读取current_goal_version_ref、current_health_plan_version_ref及计划状态；本轮可绑定m11_goal_versions / plan_versions / plan_states。']],[5.5,11.5])
    p('M03不得INSERT或缓存为新权威；只读投影须按来源Guard和权限重建，不能从M04TaskPlanVersion推断正式计划。旧m03_projection_field_map.json的PORT_ONLY阶段标记保留为历史，当前物理绑定仅在本候选规格及ownership registry记录，不代替CR-032/CR-033正式批准。')
    p('负向验收必须覆盖：技术验证者与规划者相同、缺必检断言、专业角色/动作缺口、过期或撤回决定、修改后复用旧审批、用户确认旧版本、监护权失效、epoch变化、事实不再eligible、M08合成规则冒生产、SAFETY_HOLD、回执跨事务重用、并发版本冲突、工作项关闭或付款触发激活、任一K1守卫失效。')
    p('可复现脚本和结果：verify_m07_m09_m11_m17_delivery.py、tests/test_m07_m09_m11_m17_contracts.py及m07_m09_m11_m17_验证结果.json。Python合成断言与静态SQL检查已分项记录；真实PG16外键/RLS/触发器、撤回与激活并发、B/C端身份、资质发行方验真及K1端到端均需后续集成，不得标为已通过。')
    p('内部依据为01号唯一基线第4、9、10章、M02 V1.2、M04 V1.1、04号M08、05号M16、06号M03及07号M07/M09候选规格。本文定义工程职责和门禁，不新增医学阈值、地方执业法律结论或审批豁免。专业角色和法域政策须由获授权Owner审核发布。')
    s.save('08_M11正式健康计划版本与M17专业审核双侧闭环工程规格_V1.0候选版')

if __name__=='__main__':nutrition();workflow()
