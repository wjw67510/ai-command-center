import json, os, pathlib
task_id = os.environ.get('TASK_ID') or os.environ['GITHUB_RUN_ID']
pr_file = pathlib.Path('ai-agent-result/PR_URL.txt')
receipt = {
    'schema_version': 1,
    'task_id': task_id,
    'repository': os.environ['GITHUB_REPOSITORY'],
    'workflow_run_id': os.environ['GITHUB_RUN_ID'],
    'workflow_run_url': os.environ['GITHUB_SERVER_URL'] + '/' + os.environ['GITHUB_REPOSITORY'] + '/actions/runs/' + os.environ['GITHUB_RUN_ID'],
    'commit_sha': os.environ['GITHUB_SHA'],
    'mode': os.environ.get('TASK_MODE', 'unknown'),
    'task_goal': os.environ.get('TASK_GOAL', ''),
    'execution_status': os.environ.get('JOB_STATUS', 'unknown'),
    'pull_request_url': pr_file.read_text(encoding='utf-8').strip() if pr_file.exists() else None
}
out = pathlib.Path('command-center-receipt/receipt.json')
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
