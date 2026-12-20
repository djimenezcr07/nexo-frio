"""Optional robustness check for alternate simulated years (not external validation)."""
import json
from pathlib import Path
from threadpoolctl import threadpool_limits
from src.simulate import aggregate,generate
from src.run import calculate

SEEDS=(101,202,303)
out=[]
with threadpool_limits(limits=1):
    for seed in SEEDS:
        result,*_=calculate(aggregate(generate(seed=seed)))
        m={x['id']:x for x in result['models']}
        out.append(dict(seed=seed, test_lots=result['split']['test']['lots'],
                        rule_caught=m['rule']['caught'], boost_caught=m['boost']['caught'],
                        savings_crc=m['boost']['savings_crc']))
text=json.dumps(out,ensure_ascii=False,indent=2)+'\n'
(Path(__file__).parent/'alternate_seeds.json').write_text(text,encoding='utf-8')
print(text,end='')
