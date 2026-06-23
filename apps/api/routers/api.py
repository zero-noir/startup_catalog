from fastapi import APIRouter
from pydantic import BaseModel, Field
import json
from pathlib import Path
from services.ai_client import AIClient

router = APIRouter()
DATA = Path(__file__).resolve().parents[1] / 'data' / 'agents.json'

def load_agents():
    return json.loads(DATA.read_text(encoding='utf-8'))

class ComposeRequest(BaseModel):
    objective: str = Field(min_length=5)
    agent_ids: list[str] = []
    constraints: str = ''
    output_format: str = 'operating_workflow'

class ExportRequest(BaseModel):
    payload: dict

def _yaml_scalar(value):
    text = str(value).replace('\n', ' ').strip()
    if any(ch in text for ch in [':', '#', '-', '{', '}', '[', ']']) or len(text) > 70:
        return json.dumps(text, ensure_ascii=False)
    return text

def to_yaml(obj, indent=0):
    pad = '  ' * indent
    if isinstance(obj, dict):
        lines = []
        for k, v in obj.items():
            if isinstance(v, (dict, list)):
                lines.append(f"{pad}{k}:")
                lines.append(to_yaml(v, indent + 1))
            else:
                lines.append(f"{pad}{k}: {_yaml_scalar(v)}")
        return '\n'.join(lines)
    if isinstance(obj, list):
        lines = []
        for item in obj:
            if isinstance(item, dict):
                lines.append(f"{pad}-")
                lines.append(to_yaml(item, indent + 1))
            else:
                lines.append(f"{pad}- {_yaml_scalar(item)}")
        return '\n'.join(lines)
    return f"{pad}{_yaml_scalar(obj)}"

def fallback_workflow(req: ComposeRequest, selected: list[dict]) -> dict:
    owners = selected or [{'title': 'Strategy Architect'}, {'title': 'Product Lead'}, {'title': 'Finance Lead'}, {'title': 'Delivery Lead'}]
    def owner(i, default):
        return owners[i]['title'] if len(owners) > i else default
    workflow = {
        'objective': req.objective,
        'selected_agents': selected,
        'workflow_steps': [
            {'title': 'Define the decision frame', 'owner': owner(0, 'Strategy Architect'), 'action': 'Convert the objective into one decision, required inputs, assumptions, and success criteria.', 'output': 'decision_brief.md'},
            {'title': 'Diagnose constraints and economics', 'owner': owner(1, 'Finance / Analytics Lead'), 'action': 'Map budget, margin, CAC, activation, and execution constraints before recommending actions.', 'output': 'constraint_map.yaml'},
            {'title': 'Generate experiments and operating moves', 'owner': owner(2, 'Product / Media Lead'), 'action': 'Create focused experiments with owner, trigger, metric, expected decision, and review date.', 'output': 'experiment_queue.yaml'},
            {'title': 'Create execution handoff', 'owner': owner(3, 'Project Shepherd'), 'action': 'Translate selected moves into task events, communication drafts, and weekly operating cadence.', 'output': 'handoff_packet.yaml'},
        ],
        'execution_events': [
            {'event': 'workflow.created', 'target': 'internal', 'payload': 'selected agents, objective, constraints'},
            {'event': 'email.draft_requested', 'target': 'smtp_or_gmail_adapter', 'payload': 'owner update / decision memo draft'},
            {'event': 'task.sync_requested', 'target': 'mcp_trello_or_linear_adapter', 'payload': 'experiment queue and owners'},
            {'event': 'metrics.review_scheduled', 'target': 'calendar_or_ops_review', 'payload': 'weekly review cadence'},
        ],
        'integration_hooks': [
            {'name': 'SMTP Email Draft', 'status': 'blueprint', 'requires': ['SMTP_HOST', 'SMTP_USER', 'SMTP_PASSWORD'], 'use_case': 'send founder update or owner handoff email'},
            {'name': 'MCP Task Server', 'status': 'blueprint', 'requires': ['MCP_SERVER_URL'], 'use_case': 'push workflow events into Trello, Linear, or Jira'},
            {'name': 'YAML Export', 'status': 'ready', 'requires': [], 'use_case': 'copy workflow into automation tools or repo docs'},
        ],
        'operating_risks': ['Agent stack has no single decision owner', 'Experiments may run without a metric owner', 'Channel spend may increase before activation or margin is clear'],
        'success_metrics': ['Decision cycle time', 'Experiment completion rate', 'CAC payback movement', 'Gross margin movement', 'Weekly owner follow-through'],
        'handoff_brief': 'Use the selected agents as an orchestration layer: strategy frames the decision, finance constrains it, product/media test it, and delivery converts it into trackable execution events.',
    }
    workflow['yaml_export'] = to_yaml({k: v for k, v in workflow.items() if k != 'selected_agents'})
    return workflow

@router.get('/health')
def health():
    agents = load_agents()
    return {'ok': True, 'app': 'startup_agent_catalog', 'agents': len(agents), 'ai_enabled': AIClient().enabled(), 'domains': sorted({a['domain'] for a in agents})}

@router.get('/agents')
def agents():
    return load_agents()

@router.get('/domains')
def domains():
    all_agents = load_agents()
    return [{'domain': d, 'count': sum(1 for a in all_agents if a['domain'] == d)} for d in sorted({a['domain'] for a in all_agents})]

@router.post('/compose')
async def compose(req: ComposeRequest):
    all_agents = load_agents()
    selected = [a for a in all_agents if a['id'] in req.agent_ids] or all_agents[:5]
    fallback = fallback_workflow(req, selected)
    system = (
        'You are a senior startup operating architect. Compose a practical agentic workflow, not a toy demo. '
        'Return valid JSON with objective, selected_agents, workflow_steps, execution_events, integration_hooks, '
        'operating_risks, success_metrics, handoff_brief, yaml_export. Keep outputs concrete and implementation-ready.'
    )
    user = f'Objective: {req.objective}\nConstraints: {req.constraints}\nOutput format: {req.output_format}\nSelected agents: {json.dumps(selected)[:11000]}'
    result = await AIClient().complete_json(system, user, fallback)
    # Ensure required production fields exist even when the model omits them.
    for key, value in fallback.items():
        result.setdefault(key, value)
    if not result.get('yaml_export'):
        result['yaml_export'] = to_yaml({k: v for k, v in result.items() if k not in {'selected_agents', 'yaml_export'}})
    return result

@router.post('/export/yaml')
def export_yaml(req: ExportRequest):
    return {'yaml': to_yaml(req.payload)}
