"""Closed synthetic graph fixtures, not a clinically approved knowledge release."""
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
import hashlib, json
B=Path(__file__).resolve().parent; SS=B.parents[1]/'00_权威合同_SingleSource'
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def uid(code):return str(uuid5(NAMESPACE_URL,'fm-v14/m16/synthetic/'+code))
def protect():
    p=B/'m16_m03_原件起始指纹.json'
    if p.exists():return
    root=B.parents[1]
    files=[p for p in root.rglob('*') if p.is_file() and '.git' not in p.parts and '__pycache__' not in p.parts
       and '99_审阅缓存' not in p.parts and not any('审阅缓存' in part for part in p.parts) and p.name!='build_m16_seed.py']
    dump(p,{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})

def build():
    sources={
      'FOLATE':('https://www.reactome.org/content/detail/R-HSA-196757','MECHANISM_DATABASE','EVIDENCE_TIER_C'),
      'B12':('https://ods.od.nih.gov/factsheets/VitaminB12-HealthProfessional/','EXPERT_REFERENCE','EVIDENCE_TIER_C'),
      'TCA':('https://www.ncbi.nlm.nih.gov/books/NBK556032/','BIOCHEMICAL_MECHANISM','EVIDENCE_TIER_C'),
      'BIOTRANSFORM':('https://pubmed.ncbi.nlm.nih.gov/22974737/','MECHANISTIC_REVIEW','EVIDENCE_TIER_C'),
      'KYNURENINE':('https://pubmed.ncbi.nlm.nih.gov/31488951/','MECHANISTIC_REVIEW','EVIDENCE_TIER_C'),
      'GUT':('https://pubmed.ncbi.nlm.nih.gov/30640940/','HUMAN_ASSAY_VALIDATION','EVIDENCE_TIER_B'),
      'CALPROTECTIN':('https://webfiles.gi.org/links/PCC/ACG_Clinical_Guideline__Management_of_Irritable.11.pdf','CLINICAL_GUIDELINE','EVIDENCE_TIER_A'),
      'THYROID':('https://www.thyroid.org/thyroid-function-tests/','SOCIETY_REFERENCE','EVIDENCE_TIER_C'),
      'ENDOCRINE':('https://www.ncbi.nlm.nih.gov/books/NBK278995/','EXPERT_REFERENCE','EVIDENCE_TIER_C'),
      'SCFA':('https://pubmed.ncbi.nlm.nih.gov/12324374/','BIOCHEMICAL_MECHANISM','EVIDENCE_TIER_C'),
      'CROSSFEED':('https://pubmed.ncbi.nlm.nih.gov/40269463/','BIOCHEMICAL_MECHANISM','EVIDENCE_TIER_C'),
      'LPS':('https://pubmed.ncbi.nlm.nih.gov/26466961/','BIOCHEMICAL_MECHANISM','EVIDENCE_TIER_C'),
      'ESTROGEN':('https://pubmed.ncbi.nlm.nih.gov/11555828/','BIOCHEMICAL_MECHANISM','EVIDENCE_TIER_C'),
      'MTHFR_LIMIT':('https://pubmed.ncbi.nlm.nih.gov/23288205/','CLINICAL_GUIDELINE','EVIDENCE_TIER_A'),
      'POLICY':('PROJECT_CANDIDATE_SAFETY_POLICY_NOT_CLINICAL_EVIDENCE','PLATFORM_POLICY','EVIDENCE_TIER_C')}
    nodes={}; edges=[]; systems={k:[] for k in ['ONE_CARBON','TCA_ENERGY','BIOTRANSFORMATION','TRYPTOPHAN','GUT_BRAIN','ENDOCRINE']}
    def n(code,kind='METABOLITE',label=None,metric=None,source=None,caution=None):
        if code not in nodes:
            nodes[code]=dict(node_id=uid(code),canonical_code=code,node_type=kind,label=label or code,
              pathway_codes=[],metric_code=metric,evidence_source_ref=source or current_source,
              clinical_use='MECHANISTIC_CONTEXT_ONLY',caution=caution)
        if current not in nodes[code]['pathway_codes']:nodes[code]['pathway_codes'].append(current)
        if code not in systems[current]:systems[current].append(code)
        return code
    def e(a,b,relation='CONVERTS_TO',enzyme=None,source=None,semantics='BIOCHEMICAL',condition=None,m08=None):
        assert a in nodes and b in nodes,(a,b)
        index=len(edges)+1
        edges.append(dict(edge_id=uid('EDGE-'+str(index)),from_code=a,to_code=b,relation_type=relation,
          pathway_code=current,enzyme_code=enzyme,evidence_source_ref=source or current_source,
          evidence_tier='EVIDENCE_TIER_C',grade_level='NOT_ASSESSED',edge_semantics='ASSOCIATION' if semantics=='BIOCHEMICAL' and ('ASSOCIAT' in relation or relation=='MEASURES') else semantics,
          condition_code=condition,m08_rule_binding_ref=m08,clinical_causality_claim=False))
    def rx(code,substrates,products,enzyme,cofactors=()):
        n(code,'REACTION');n(enzyme,'ENZYME')
        e(enzyme,code,'CATALYZES')
        for x in substrates:n(x);e(x,code,'SUBSTRATE_OF')
        for x in products:n(x);e(code,x,'PRODUCES')
        for x in cofactors:n(x,'COFACTOR');e(x,code,'COFACTOR_OF')
    current='ONE_CARBON';current_source='FOLATE'
    rx('SHMT_REACTION',['SERINE','THF'],['GLYCINE','5_10_METHYLENE_THF'],'SHMT1_2',['B6_PLP'])
    rx('MTHFR_REACTION',['5_10_METHYLENE_THF'],['5_MTHF'],'MTHFR_ENZYME',['B2_FAD','NADPH'])
    rx('MTR_REACTION',['5_MTHF','HOMOCYSTEINE'],['METHIONINE','THF'],'MTR',['B12_METHYLCOBALAMIN'])
    rx('MAT_REACTION',['METHIONINE'],['SAM'],'MAT1A_2A',['ATP','MAGNESIUM'])
    rx('METHYL_TRANSFER',['SAM'],['SAH'],'METHYLTRANSFERASES')
    rx('AHCY_REACTION',['SAH'],['HOMOCYSTEINE','ADENOSINE'],'AHCY')
    rx('CBS_REACTION',['HOMOCYSTEINE','SERINE'],['CYSTATHIONINE'],'CBS_ENZYME',['B6_PLP'])
    rx('CTH_REACTION',['CYSTATHIONINE'],['CYSTEINE'],'CTH',['B6_PLP'])
    rx('BHMT_REACTION',['HOMOCYSTEINE','BETAINE'],['METHIONINE','DIMETHYLGLYCINE'],'BHMT',['ZINC'])
    rx('MUT_REACTION',['METHYLMALONYL_COA'],['SUCCINYL_COA'],'MMUT',['B12_ADENOSYLCOBALAMIN'])
    rx('FTCD_REACTION',['FIGLU','THF'],['GLUTAMATE','5_FORMIMINO_THF'],'FTCD')
    rx('COMT_REACTION',['CATECHOL','SAM'],['METHYLATED_CATECHOL','SAH'],'COMT_ENZYME',['MAGNESIUM'])
    for gene,enzyme in [('MTHFR','MTHFR_ENZYME'),('COMT','COMT_ENZYME'),('CBS','CBS_ENZYME')]:
        n(gene,'GENE_LOCUS',caution='Common variant is not enzyme activity, diagnosis, or dose indication');e(gene,enzyme,'ENCODES')
    for code,met in [('HCY','HOMOCYSTEINE'),('SAM','SAM'),('SAH','SAH'),('MMA','METHYLMALONYL_COA'),('FIGLU','FIGLU')]:
        n('METRIC_'+code,'METRIC',metric=code);e('METRIC_'+code,met,'ASSAY_ASSOCIATED_WITH' if code=='MMA' else 'MEASURES',source='B12' if code=='MMA' else None)
    n('RATIO_SAM_SAH','METRIC',metric='SAM_SAH_RATIO',caution='M07 operator result, no universal methylation diagnosis');e('RATIO_SAM_SAH','METHYL_TRANSFER','ASSOCIATED_WITH')
    current='TCA_ENERGY';current_source='TCA'
    rx('GLYCOLYSIS',['GLUCOSE'],['PYRUVATE'],'GLYCOLYTIC_ENZYMES',['NAD','MAGNESIUM'])
    rx('LDH_REACTION',['PYRUVATE'],['LACTATE'],'LDH',['NADH']);e('LDH_REACTION','PYRUVATE','REVERSIBLE_CONTEXT')
    rx('PDH_REACTION',['PYRUVATE'],['ACETYL_COA'],'PDH_COMPLEX',['B1_TPP','LIPOATE','B2_FAD','NAD','COA'])
    rx('CPT1_REACTION',['LONG_CHAIN_ACYL_COA','CARNITINE'],['ACYLCARNITINE'],'CPT1A_B')
    n('CACT','TRANSPORTER');n('ACYLCARNITINE_MATRIX');e('ACYLCARNITINE','CACT','TRANSPORT_SUBSTRATE');e('CACT','ACYLCARNITINE_MATRIX','TRANSPORTS')
    rx('CPT2_REACTION',['ACYLCARNITINE_MATRIX'],['MATRIX_ACYL_COA','CARNITINE'],'CPT2')
    rx('BETA_OXIDATION',['MATRIX_ACYL_COA'],['ACETYL_COA'],'BETA_OXIDATION_ENZYMES',['B2_FAD','NAD','COA'])
    rx('CS_REACTION',['ACETYL_COA','OXALOACETATE'],['CITRATE'],'CITRATE_SYNTHASE')
    rx('ACO_REACTION',['CITRATE'],['ISOCITRATE'],'ACONITASE',['FE_S_CLUSTER'])
    rx('IDH_REACTION',['ISOCITRATE'],['ALPHA_KETOGLUTARATE'],'IDH3',['NAD','MAGNESIUM'])
    rx('OGDH_REACTION',['ALPHA_KETOGLUTARATE'],['SUCCINYL_COA'],'OGDH_COMPLEX',['B1_TPP','LIPOATE','B2_FAD','NAD','COA'])
    rx('SCS_REACTION',['SUCCINYL_COA'],['SUCCINATE'],'SUCCINYL_COA_SYNTHETASE',['GDP_ADP','PHOSPHATE'])
    rx('SDH_REACTION',['SUCCINATE'],['FUMARATE'],'SUCCINATE_DEHYDROGENASE',['B2_FAD','COQ'])
    rx('FH_REACTION',['FUMARATE'],['MALATE'],'FUMARASE')
    rx('MDH_REACTION',['MALATE'],['OXALOACETATE'],'MDH2',['NAD'])
    for code in ['PYRUVATE','LACTATE','CITRATE','ISOCITRATE','ALPHA_KETOGLUTARATE','SUCCINATE','FUMARATE','MALATE']:
        n('METRIC_'+code,'METRIC',metric=code);e('METRIC_'+code,code,'MEASURES')
    current='BIOTRANSFORMATION';current_source='BIOTRANSFORM'
    rx('PHASE_I_OXIDATION',['XENOBIOTIC_PARENT'],['FUNCTIONALIZED_METABOLITE'],'CYP450',['NADPH','OXYGEN'])
    for reaction,enzyme,cofactor in [('GLUCURONIDATION','UGT','UDP_GLUCURONATE'),('SULFATION','SULT','PAPS'),('GSH_CONJUGATION','GST','GLUTATHIONE'),('ACETYLATION','NAT','ACETYL_COA'),('METHYLATION','METHYLTRANSFERASES','SAM')]:
        rx(reaction,['FUNCTIONALIZED_METABOLITE'],['CONJUGATED_METABOLITE'],enzyme,[cofactor])
    n('PHASE_III_EXPORT','PROCESS');n('ABCC2','TRANSPORTER');n('ABCB1','TRANSPORTER');n('BILIARY_RENAL_EXCRETION','PROCESS')
    e('CONJUGATED_METABOLITE','PHASE_III_EXPORT','TRANSPORT_SUBSTRATE');e('ABCC2','PHASE_III_EXPORT','MEDIATES');e('PHASE_III_EXPORT','BILIARY_RENAL_EXCRETION','UPSTREAM_OF')
    n('PHASE_II_REVIEW_CLEAR','SAFETY_CONDITION');n('PHASE_III_REVIEW_CLEAR','SAFETY_CONDITION');n('PROPOSED_PHASE_I_INDUCTION','INTERVENTION')
    for prerequisite in ['PHASE_II_REVIEW_CLEAR','PHASE_III_REVIEW_CLEAR']:
        e(prerequisite,'PROPOSED_PHASE_I_INDUCTION','REQUIRES_BEFORE',source='POLICY',semantics='ACTION_PREREQUISITE',m08='M08-BIOTRANSFORM-PRECONDITION')
    e('XENOBIOTIC_PARENT','GLUCURONIDATION','CAN_ENTER_DIRECTLY',condition='FUNCTIONAL_GROUP_AVAILABLE')
    current='TRYPTOPHAN';current_source='KYNURENINE'
    rx('TPH_REACTION',['TRYPTOPHAN'],['5_HTP'],'TPH1_2',['BH4','IRON'])
    rx('DDC_REACTION',['5_HTP'],['SEROTONIN_5HT'],'DDC',['B6_PLP'])
    rx('AANAT_REACTION',['SEROTONIN_5HT'],['N_ACETYLSEROTONIN'],'AANAT',['ACETYL_COA'])
    rx('ASMT_REACTION',['N_ACETYLSEROTONIN'],['MELATONIN'],'ASMT',['SAM'])
    rx('IDO_TDO_REACTION',['TRYPTOPHAN'],['N_FORMYL_KYNURENINE'],'IDO1_TDO2',['HEME','OXYGEN'])
    rx('AFMID_REACTION',['N_FORMYL_KYNURENINE'],['KYNURENINE'],'AFMID')
    rx('KAT_REACTION',['KYNURENINE'],['KYNURENIC_ACID'],'KAT',['B6_PLP'])
    rx('KMO_REACTION',['KYNURENINE'],['3_HYDROXYKYNURENINE'],'KMO',['B2_FAD','NADPH'])
    rx('KYNU_REACTION',['3_HYDROXYKYNURENINE'],['3_HYDROXYANTHRANILATE'],'KYNU',['B6_PLP'])
    rx('HAAO_REACTION',['3_HYDROXYANTHRANILATE'],['ACMS'],'HAAO',['IRON'])
    n('QUINOLINATE');n('ACMSD','ENZYME');e('ACMS','QUINOLINATE','SPONTANEOUS_CONVERSION');e('ACMSD','ACMS','DIVERTS_SUBSTRATE')
    rx('QPRT_REACTION',['QUINOLINATE'],['NAD_PRECURSOR'],'QPRT',['PRPP'])
    n('INFLAMMATORY_CYTOKINE_SIGNAL','PROCESS');e('INFLAMMATORY_CYTOKINE_SIGNAL','IDO1_TDO2','INDUCES_CONTEXT_DEPENDENT',condition='IDO1_BRANCH_NOT_TDO_EQUIVALENCE')
    n('GLUCOCORTICOID_SIGNAL','PROCESS');e('GLUCOCORTICOID_SIGNAL','IDO1_TDO2','INDUCES_CONTEXT_DEPENDENT',condition='TDO2_BRANCH')
    n('NMDA_EXCITOTOXIC_CONTEXT','PHENOTYPE');e('QUINOLINATE','NMDA_EXCITOTOXIC_CONTEXT','MECHANISTIC_ASSOCIATION',condition='TISSUE_AND_CONCENTRATION_DEPENDENT')
    n('METRIC_KYN_TRP_RATIO','METRIC',metric='KYN_TRP_RATIO');n('METRIC_QUINOLINATE','METRIC',metric='QUINOLINATE')
    for action in ['SUPPLEMENT_TRYPTOPHAN','SUPPLEMENT_5_HTP']:
        n(action,'INTERVENTION')
        for metric in ['METRIC_KYN_TRP_RATIO','METRIC_QUINOLINATE']:
            e(metric,action,'RESTRICTS_UNREVIEWED_ACTION',source='POLICY',semantics='SAFETY_CONSTRAINT',condition='HIGH_BY_M08_RELEASED_RULE',m08='M08-KYN-TRP-QUINOLINATE-REVIEW')
    current='GUT_BRAIN';current_source='GUT'
    for code in ['FAECALIBACTERIUM_PRAUSNITZII','ROSEBURIA_SPP','BIFIDOBACTERIUM_SPP']:n(code,'MICROBIAL_TAXON')
    for code in ['BUTYRATE','ACETATE','LACTATE','PROPIONATE','LPS']:n(code)
    e('FAECALIBACTERIUM_PRAUSNITZII','BUTYRATE','POTENTIAL_PRODUCES',source='SCFA',condition='STRAIN_SUBSTRATE_CONTEXT')
    e('ROSEBURIA_SPP','BUTYRATE','POTENTIAL_PRODUCES',source='SCFA',condition='STRAIN_SUBSTRATE_CONTEXT')
    e('BIFIDOBACTERIUM_SPP','ACETATE','POTENTIAL_PRODUCES',source='CROSSFEED');e('BIFIDOBACTERIUM_SPP','LACTATE','POTENTIAL_PRODUCES',source='CROSSFEED')
    n('MICROBIAL_CROSS_FEEDING','PROCESS');e('ACETATE','MICROBIAL_CROSS_FEEDING','SUBSTRATE_OF',source='SCFA');e('MICROBIAL_CROSS_FEEDING','BUTYRATE','MAY_SUPPORT',source='CROSSFEED')
    n('INTESTINAL_BARRIER','PROCESS');n('TLR4_SIGNAL','PROCESS');n('IMMUNE_ACTIVATION','PROCESS');n('GUT_BRAIN_SIGNALING','PROCESS');n('GI_SYMPTOMS','PHENOTYPE')
    e('LPS','TLR4_SIGNAL','MAY_ACTIVATE',source='LPS');e('TLR4_SIGNAL','IMMUNE_ACTIVATION','UPSTREAM_OF',source='LPS');e('INTESTINAL_BARRIER','GUT_BRAIN_SIGNALING','ASSOCIATED_WITH');e('GUT_BRAIN_SIGNALING','GI_SYMPTOMS','ASSOCIATED_WITH')
    for metric in ['ZONULIN','SIGA','FECAL_CALPROTECTIN']:
        n('METRIC_'+metric,'METRIC',metric=metric,caution='Assay-specific; no stand-alone leaky-gut or dysbiosis diagnosis')
        e('METRIC_'+metric,'INTESTINAL_BARRIER','ASSAY_ASSOCIATED_WITH',condition='NOT_CAUSAL_DIAGNOSTIC_EDGE')
    n('GASTROENTEROLOGY_REVIEW','SAFETY_CONDITION')
    e('METRIC_FECAL_CALPROTECTIN','GASTROENTEROLOGY_REVIEW','REQUIRES_RULE_EVALUATION',source='CALPROTECTIN',semantics='SAFETY_CONSTRAINT',condition='M08_AGE_CONTEXT_ALARM_RULE',m08='M08-GI-CALPROTECTIN-REFERRAL')
    current='ENDOCRINE';current_source='ENDOCRINE'
    for code in ['CRH','ACTH','CORTISOL','TRH','TSH','T4','T3','REVERSE_T3','GNRH','LH_FSH','ESTRADIOL_E2','ESTRONE_E1','2_OH_ESTROGEN','4_OH_ESTROGEN','16_ALPHA_OH_ESTROGEN']:n(code,'HORMONE')
    for a,b in [('CRH','ACTH'),('ACTH','CORTISOL'),('TRH','TSH'),('TSH','T4'),('GNRH','LH_FSH'),('LH_FSH','ESTRADIOL_E2')]:e(a,b,'STIMULATES')
    e('CORTISOL','CRH','NEGATIVE_FEEDBACK');e('CORTISOL','ACTH','NEGATIVE_FEEDBACK');e('T3','TSH','NEGATIVE_FEEDBACK');e('T4','TSH','NEGATIVE_FEEDBACK')
    for code in ['DIO1_2','DIO3','CYP1A1_2','CYP1B1','CYP3A4','COMT_ENZYME']:n(code,'ENZYME')
    n('SELENIUM','COFACTOR');e('DIO1_2','T4','ACTS_ON');e('T4','T3','CONVERTS_TO',enzyme='DIO1_2',source='THYROID');e('SELENIUM','DIO1_2','COFACTOR_DEPENDENCY')
    e('T4','REVERSE_T3','CONVERTS_TO',enzyme='DIO3',source='THYROID');e('SELENIUM','DIO3','COFACTOR_DEPENDENCY')
    e('ESTRADIOL_E2','ESTRONE_E1','REVERSIBLE_CONVERSION');e('ESTRONE_E1','2_OH_ESTROGEN','CONVERTS_TO',enzyme='CYP1A1_2',source='ESTROGEN');e('ESTRONE_E1','4_OH_ESTROGEN','CONVERTS_TO',enzyme='CYP1B1',source='ESTROGEN');e('ESTRONE_E1','16_ALPHA_OH_ESTROGEN','CONVERTS_TO',enzyme='CYP3A4',source='ESTROGEN')
    n('METHOXY_ESTROGEN');e('2_OH_ESTROGEN','METHOXY_ESTROGEN','CONVERTS_TO',enzyme='COMT_ENZYME');e('4_OH_ESTROGEN','METHOXY_ESTROGEN','CONVERTS_TO',enzyme='COMT_ENZYME')
    for code in ['FT4','FT3','RT3','FT3_RT3_RATIO','CORTISOL_TIMED','ESTROGEN_2_4_16_PROFILE']:
        n('METRIC_'+code,'METRIC',metric=code,source='THYROID' if 'T3' in code or 'T4' in code else None,caution='No routine ratio-driven diagnosis or hormone dose adjustment')
    e('METRIC_FT4','T4','MEASURES_FREE_FRACTION',source='THYROID');e('METRIC_FT3','T3','MEASURES_FREE_FRACTION',source='THYROID');e('METRIC_RT3','REVERSE_T3','MEASURES',source='THYROID')
    for item in nodes.values():item['pathway_codes'].sort()
    bindings=[dict(binding_ref=code,requested_rule_id=code,resolution_status='WAIT_RULE_NOT_IN_CURRENT_M08_RELEASE',resolved_release_ref=None,
       resolved_rule_version=None) for code in sorted({e['m08_rule_binding_ref'] for e in edges if e['m08_rule_binding_ref']})]
    data=dict(pack_id='M16-SIX-PATHWAYS-SYNTHETIC-V1',baseline_release_ref='ARCH-20261102-V1.4-CANDIDATE',
      release_ref='M16-SYNTHETIC-20261102-V1',environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY',approval_status='SYNTHETIC_TEST_FIXTURE',enabled=False,
      warning='纯合成工程夹具。拓扑不是患者诊断；生化邻接不证明因果或补充剂疗效；所有M08新绑定待发布。',
      sources=[dict(source_ref=k,url=v[0],study_design=v[1],evidence_tier=v[2],grade_level='NOT_ASSESSED',
                    version_state='CANDIDATE_SOURCE_TO_BE_CURATED',content_sha256=None) for k,v in sources.items()],
      pathways=[dict(pathway_code=k,node_codes=v) for k,v in systems.items()],nodes=list(nodes.values()),edges=edges,m08_safety_bindings=bindings,
      traversal_limits=dict(default_depth=3,max_depth=6,max_rows=200,max_frontier=1000,max_expansions=5000,statement_timeout_ms=1500),
      omitted_detail='Core engineering topology, not a genome-scale or stoichiometric flux model. No actual dosage thresholds.')
    data['manifest_sha256']=hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    dump(SS/'m16_synthetic_pathway_seed.json',data)
    print('nodes',len(nodes),'edges',len(edges),'pathways',len(systems))
if __name__=='__main__':protect();build()
