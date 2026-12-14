"""Real-model workflow regression over synthetic sources only. API usage required."""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from study_radar.agent import Sources, run_agent
from study_radar.core import load_config, require, AppError
from study_radar.evaluation import score_agent


def main():
    raw=(ROOT/'data/fixtures/agent-eval-week16.json').read_bytes()
    fixture=json.loads(raw)
    config=load_config(ROOT/'.env')
    try:
        key=require(config,'OPENAI_API_KEY')
        model=config.get('LLM_MODEL','gpt-5.4-mini')
        results=[]
        for case in fixture['cases']:
            sources=Sources({},datetime.fromisoformat(fixture['now']),demo=True,fail_source=case['fail_source'])
            result=run_agent(case['question'],sources,key,model,all_courses=case['all_courses'],view='attention')
            results.append({'name':case['name'],**score_agent(case,result),
                            'trace':result['trace'],'selected_ids':[r['id'] for r in result['items']],
                            'not_checked':result['not_checked'],'stop_reason':result['stop_reason'],
                            'model_requests':result['model_requests'],'elapsed_seconds':result['elapsed_seconds']})
        report={'synthetic':True,'evaluation_role':'workflow_regression','run_at':datetime.now(timezone.utc).isoformat(),
                'model':model,'fixture_sha256':hashlib.sha256(raw).hexdigest(),
                'agent_sha256':hashlib.sha256((ROOT/'src/study_radar/agent.py').read_bytes()).hexdigest(),
                'cases':len(results),'passed':sum(r['passed'] for r in results),'results':results,
                'limitations':'Existing demo source contents and known failure categories; no independent generalization claim. No private sources or writes.'}
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return int(any(not r['passed'] for r in results))
    except AppError as exc:
        print(json.dumps({'completed':False,'error':str(exc)},ensure_ascii=False));return 2

if __name__=='__main__':raise SystemExit(main())
