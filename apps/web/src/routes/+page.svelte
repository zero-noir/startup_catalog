<script lang="ts">
  import { api, type Agent, type ComposeResponse, type HealthResponse } from '$lib/api/client';

  type View = 'catalog' | 'workflow' | 'signals' | 'library';
  type Stage = 'select' | 'configure' | 'output';

  let agents = $state<Agent[]>([]);
  let selected = $state<string[]>([]);
  let query = $state('');
  let domain = $state('All');
  let activeView = $state<View>('catalog');
  let stage = $state<Stage>('select');
  let objective = $state('Improve launch efficiency for a small AI product with limited budget and unclear channel signal.');
  let constraints = $state('Small team, lean budget, needs clear handoffs and measurable weekly progress.');
  let composed = $state<ComposeResponse | null>(null);
  let loading = $state(false);
  let error = $state('');
  let health = $state<HealthResponse | null>(null);
  let yamlCopied = $state(false);

  const navItems: { id: View; label: string; hint: string }[] = [
    { id: 'catalog', label: 'Catalog', hint: 'choose specialists' },
    { id: 'workflow', label: 'Workflow', hint: 'configure and compose' },
    { id: 'signals', label: 'Signals', hint: 'events and integrations' },
    { id: 'library', label: 'Library', hint: 'source packs' }
  ];

  const domains = $derived(['All', ...Array.from(new Set(agents.map((a) => a.domain))).sort()]);
  const filtered = $derived(agents.filter((a) => {
    const q = query.toLowerCase();
    const matchesQ = !q || `${a.title} ${a.domain} ${a.excerpt} ${a.capability_tags.join(' ')}`.toLowerCase().includes(q);
    return matchesQ && (domain === 'All' || a.domain === domain);
  }));
  const selectedAgents = $derived(agents.filter((a) => selected.includes(a.id)));
  const sourceGroups = $derived(Array.from(new Map(agents.map((a) => [a.source, agents.filter((x) => x.source === a.source).length])).entries()).sort((a, b) => a[0].localeCompare(b[0])));

  function toggle(id: string) {
    selected = selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id];
  }

  function openWorkflow() {
    activeView = 'workflow';
    stage = selected.length ? 'configure' : 'select';
  }

  async function runCompose() {
    loading = true;
    error = '';
    try {
      composed = await api.compose({ objective, constraints, agent_ids: selected, output_format: 'yaml_and_execution_events' });
      activeView = 'workflow';
      stage = 'output';
    } catch (e) {
      error = e instanceof Error ? e.message : 'Unable to compose workflow';
    } finally {
      loading = false;
    }
  }
  function displayText(value: unknown): string {
  if (value === null || value === undefined) return '';

  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);

  if (typeof value === 'object') {
    const obj = value as Record<string, unknown>;

    return String(
      obj.title ??
      obj.name ??
      obj.label ??
      obj.metric ??
      obj.description ??
      obj.action ??
      obj.output ??
      obj.event ??
      obj.id ??
      ''
    );
  }

  return String(value);
}

function stepTitle(step: unknown): string {
  if (typeof step === 'object' && step !== null) {
    const obj = step as Record<string, unknown>;
    return String(obj.title ?? obj.name ?? obj.owner ?? 'Workflow step');
  }

  return 'Workflow step';
}

function stepAction(step: unknown): string {
  if (typeof step === 'object' && step !== null) {
    const obj = step as Record<string, unknown>;
    return String(obj.action ?? obj.description ?? obj.output ?? '');
  }

  return String(step ?? '');
}

function stepOwner(step: unknown): string {
  if (typeof step === 'object' && step !== null) {
    const obj = step as Record<string, unknown>;
    return String(obj.owner ?? 'Selected agent');
  }

  return 'Selected agent';
}

function stepOutput(step: unknown): string {
  if (typeof step === 'object' && step !== null) {
    const obj = step as Record<string, unknown>;
    return String(obj.output ?? obj.deliverable ?? '');
  }

  return '';
}

  async function copyYaml() {
  if (!composed?.yaml_export) return;

  await navigator.clipboard.writeText(composed.yaml_export);
  yamlCopied = true;

  setTimeout(() => {
    yamlCopied = false;
  }, 1600);
}



  $effect(() => {
    api.health().then((data) => health = data).catch(() => {});
    api.agents()
      .then((data) => {
        agents = data;
        selected = data.slice(0, 5).map((a) => a.id);
      })
      .catch((e) => error = String(e));
  });
</script>

<svelte:head><title>Startup Agent Catalog</title></svelte:head>

<main class="shell">
  <aside class="rail">
    <div class="mark">
      <svg viewBox="0 0 32 32" aria-hidden="true"><path d="M8 17.5 14.4 6h9.2L17 17.5 23.5 26h-9.3L8 17.5Z"/></svg>
      <span>AgentOS</span>
    </div>

    <nav aria-label="Workspace sections">
      {#each navItems as item}
        <button type="button" class:active={activeView === item.id} onclick={() => activeView = item.id}>
          <strong>{item.label}</strong>
          <small>{item.hint}</small>
        </button>
      {/each}
    </nav>

    <div class="rail-note">
      <span class:online={health?.ai_enabled}></span>
      {health?.ai_enabled ? 'AI model connected' : 'Offline planning mode'} · {health?.agents ?? agents.length} curated specialists
    </div>
  </aside>

  <section class="workspace">
    <header class="topbar">
      <div>
        <p class="eyebrow">Agentic orchestration workspace</p>
        <h1>Build a useful operating workflow from real specialist agents.</h1>
      </div>
      <div class="top-actions">
        <button type="button" class="secondary" onclick={() => { activeView = 'catalog'; stage = 'select'; }}>Select agents</button>
        <button type="button" onclick={openWorkflow} disabled={!selected.length}>Configure workflow</button>
      </div>
    </header>

    {#if activeView === 'catalog'}
      <section class="single-panel catalog-panel">
        <div class="panel-head">
          <div>
            <h2>Select specialist agents</h2>
            <p>{filtered.length} visible · {selectedAgents.length} selected</p>
          </div>
          <input aria-label="Search capability" placeholder="Search capability" bind:value={query}/>
        </div>

        <div class="chips">
          {#each domains as d}
            <button type="button" class:active={domain===d} onclick={() => domain=d}>{d}</button>
          {/each}
        </div>

        <div class="agent-list">
          {#each filtered as agent}
            <button type="button" class="agent-card" class:selected={selected.includes(agent.id)} onclick={() => toggle(agent.id)}>
              <div class="agent-top">
                <span>{agent.domain}</span>
                <span class="check" class:checked={selected.includes(agent.id)} aria-hidden="true"></span>
              </div>
              <h3>{agent.title}</h3>
              <p>{agent.excerpt}</p>
              <div class="tags">
                {#each agent.capability_tags.slice(0,4) as tag}<small>{tag}</small>{/each}
              </div>
            </button>
          {/each}
        </div>

        <footer class="panel-footer">
          <p>Select only the capabilities needed for the decision. The workflow section renders next.</p>
          <button type="button" onclick={openWorkflow} disabled={!selected.length}>Continue with {selectedAgents.length} agents</button>
        </footer>
      </section>
    {/if}

    {#if activeView === 'workflow'}
      {#if stage === 'configure'}
        <section class="workflow-grid">
          <div class="brief-card">
            <div class="panel-head"><div><h2>Configure workflow</h2><p>Objective, constraints, and output format</p></div></div>
            <label for="objective-input">Operating objective</label>
            <textarea id="objective-input" bind:value={objective}></textarea>
            <label for="constraints-input">Constraints</label>
            <textarea id="constraints-input" bind:value={constraints}></textarea>
            {#if error}<p class="error">{error}</p>{/if}
            <div class="button-row">
              <button type="button" class="secondary" onclick={() => { activeView = 'catalog'; stage = 'select'; }}>Adjust agents</button>
              <button type="button" onclick={runCompose} disabled={loading}>{loading ? 'Composing…' : 'Generate workflow'}</button>
            </div>
          </div>

          <aside class="selection-panel">
            <h2>Selected stack</h2>
            <p>{selectedAgents.length} agents ready for orchestration</p>
            <div class="mini-stack">
              {#each selectedAgents as a}
                <div><strong>{a.title}</strong><span>{a.domain} · {a.capability_tags.slice(0,3).join(' · ')}</span></div>
              {/each}
            </div>
          </aside>
        </section>
      {:else if stage === 'output' && composed}
        <section class="output-grid">
          <div class="output-card">
            <div class="mode">{composed.ai_mode}</div>
            <h2>Workflow draft</h2>
            <p class="summary">{composed.handoff_brief}</p>
            {#each composed.workflow_steps as step, i}
  <div class="step">
    <b>{String(i + 1).padStart(2, '0')}</b>
    <div>
      <h3>{stepTitle(step)}</h3>
      <p>{stepAction(step)}</p>
      <span>
        {stepOwner(step)}
        {#if stepOutput(step)}
          → {stepOutput(step)}
        {/if}
      </span>
    </div>
  </div>
{/each}
          </div>

          <aside class="output-side">
  {#if composed.execution_events?.length}
    <section>
      <h3>Execution events</h3>
      {#each composed.execution_events as event}
        <div class="event">
          <strong>{displayText(event.event)}</strong>
          <span>{displayText(event.target)}</span>
          <p>{displayText(event.payload)}</p>
        </div>
      {/each}
    </section>
  {/if}

  {#if composed.success_metrics?.length}
    <section>
      <h3>Success metrics</h3>
      <ul>
        {#each composed.success_metrics as metric}
          <li>{displayText(metric)}</li>
        {/each}
      </ul>
    </section>
  {/if}

  {#if composed.yaml_export}
  <section class="yaml-section">
    <h3>YAML export</h3>

    <button type="button" class="copy-yaml-button" onclick={copyYaml}>
      {yamlCopied ? 'Copied' : 'Copy YAML'}
    </button>

    <pre>{composed.yaml_export}</pre>
  </section>
{/if}
</aside>        
</section>
      {:else}
        <section class="empty-state">
          <h2>Select agents first</h2>
          <p>The workflow composer only appears after you select the capabilities required for the operating decision.</p>
          <button type="button" onclick={() => activeView = 'catalog'}>Go to catalog</button>
        </section>
      {/if}
    {/if}

    {#if activeView === 'signals'}
      <section class="single-panel signals-panel">
        <div class="panel-head"><div><h2>Signals and integration hooks</h2><p>Useful outputs beyond chat text</p></div></div>
        <div class="signal-grid">
          <article><strong>YAML workflow export</strong><p>Ready for repo docs, automation scripts, or handoff packets.</p></article>
          <article><strong>SMTP email draft blueprint</strong><p>Can be wired to SMTP credentials for owner updates and follow-up emails.</p></article>
          <article><strong>MCP task sync blueprint</strong><p>Designed to push events into Trello, Linear, Jira, or another free MCP-compatible server.</p></article>
          <article><strong>Operating review cadence</strong><p>Turns workflow outputs into weekly decision, metric, and owner review events.</p></article>
        </div>
        {#if composed}
          <h3>Current generated events</h3>
          <div class="events-list">{#each composed.execution_events as event}<div class="event"><strong>{event.event}</strong><span>{event.target}</span><p>{event.payload}</p></div>{/each}</div>
        {:else}
          <p class="muted">Generate a workflow to render concrete execution events.</p>
        {/if}
      </section>
    {/if}

    {#if activeView === 'library'}
      <section class="single-panel library-panel">
        <div class="panel-head"><div><h2>Source library</h2></div></div>
        <div class="library-grid">
          {#each sourceGroups as [source, count]}
            <article><strong>{source}</strong><span>{count} specialists</span></article>
          {/each}
        </div>
      </section>
    {/if}
  </section>
</main>

<style>
  :global(body){margin:0;font-family:Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;background:#fbfaf7;color:#191816;font-size:14px;}
  .shell{min-height:100vh;display:grid;grid-template-columns:236px minmax(0,1fr)}
  .copy-yaml-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin: 0 0 10px 0;
  width: fit-content;
  border: 1px solid #d8cbb9;
  background: #fffdf9;
  color: #191816;
  border-radius: 999px;
  padding: 7px 12px;
  font-size: 12px;
  cursor: pointer;
}
  .rail{border-right:1px solid #e7e2d8;background:#fffdf8;padding:22px 18px;display:flex;flex-direction:column;gap:28px;position:sticky;top:0;height:100vh;box-sizing:border-box}.mark{display:flex;align-items:center;gap:10px;font-weight:650;letter-spacing:-.02em}.mark svg{width:28px;height:28px;fill:#181713}.mark span{font-size:15px}
  nav{display:grid;gap:6px}nav button{text-align:left;border:0;background:transparent;border-radius:12px;padding:10px;color:#6d675d;cursor:pointer}nav button.active,nav button:hover{background:#f1eee7;color:#181713}nav strong{display:block;font-size:13px}nav small{font-size:11px;opacity:.72}.rail-note{margin-top:auto;color:#777064;font-size:12px;line-height:1.55;border-top:1px solid #eee8dd;padding-top:18px}.rail-note span{display:inline-block;width:7px;height:7px;border-radius:50%;background:#b9afa0;margin-right:7px}.rail-note span.online{background:#2e8c57}
  .workspace{padding:24px 28px 34px}.topbar{display:flex;justify-content:space-between;gap:24px;align-items:flex-start;margin-bottom:22px}.eyebrow{margin:0 0 8px;color:#8a6d38;text-transform:uppercase;letter-spacing:.12em;font-size:11px}.topbar h1{margin:0;font-size:28px;line-height:1.08;letter-spacing:-.04em;max-width:760px;font-weight:660}.top-actions,.button-row{display:flex;gap:8px;align-items:center}button{border:0;background:#191816;color:white;padding:10px 14px;border-radius:999px;font-size:13px;cursor:pointer}button:disabled{opacity:.45;cursor:not-allowed}.secondary{background:#fffdf9;color:#191816;border:1px solid #e3dacb}
  .single-panel,.brief-card,.selection-panel,.output-card,.output-side{background:#fff;border:1px solid #e9e3d7;border-radius:22px;padding:16px;box-shadow:0 20px 60px rgba(58,45,24,.035)}.panel-head{display:flex;justify-content:space-between;gap:16px;align-items:center;margin-bottom:12px}.panel-head h2,h2{font-size:16px;margin:0;letter-spacing:-.02em}.panel-head p,.selection-panel p,.muted{font-size:12px;color:#777064;margin:3px 0 0}.panel-head input{max-width:240px}label{display:block;font-size:12px;color:#6e675e;margin:12px 0 8px}textarea,input{width:100%;box-sizing:border-box;border:1px solid #e6dfd3;background:#fffdf9;border-radius:12px;padding:10px 12px;font:inherit;color:#191816;outline:none}textarea{min-height:120px;resize:vertical;line-height:1.5}
  .chips{display:flex;gap:8px;overflow:auto;padding-bottom:8px;margin-bottom:10px}.chips button{white-space:nowrap;border:1px solid #e5ded2;background:#fffdf9;color:#675f53;border-radius:999px;padding:7px 10px;font-size:12px}.chips button.active{background:#191816;color:#fff;border-color:#191816}.agent-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;max-height:58vh;overflow:auto;padding-right:4px}.agent-card{border:1px solid #ece5da;border-radius:16px;padding:13px;background:#fffdf9;cursor:pointer;transition:.15s;text-align:left;color:inherit;font:inherit}.agent-card:hover,.agent-card.selected{border-color:#191816;box-shadow:0 10px 30px rgba(20,20,18,.06)}.agent-top{display:flex;justify-content:space-between;align-items:center}.agent-top span:first-child{font-size:11px;color:#8a6d38}.check{width:14px;height:14px;border-radius:4px;border:1px solid #c9bba8;background:white}.check.checked{background:#191816;border-color:#191816}.agent-card h3{font-size:14px;line-height:1.25;margin:10px 0 7px}.agent-card p{font-size:12px;line-height:1.45;color:#655f55;margin:0;display:-webkit-box;-webkit-line-clamp:3;line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}.tags{display:flex;flex-wrap:wrap;gap:5px;margin-top:10px}.tags small{background:#f2eee7;color:#635c52;border-radius:999px;padding:4px 7px;font-size:11px}.panel-footer{display:flex;justify-content:space-between;gap:16px;align-items:center;border-top:1px solid #eee7dc;margin-top:14px;padding-top:14px}.panel-footer p{font-size:12px;color:#746d62;margin:0}
  .workflow-grid,.output-grid{display:grid;grid-template-columns:minmax(0,1fr) 420px;gap:16px}.mini-stack{display:grid;gap:8px;margin-top:14px;max-height:520px;overflow:auto}.mini-stack div{border:1px solid #eee7dc;background:#fffdf9;border-radius:14px;padding:10px}.mini-stack strong{font-size:13px;display:block}.mini-stack span{font-size:12px;color:#716a60}.mode{display:inline-flex;font-size:11px;border:1px solid #dfd6c8;border-radius:999px;padding:5px 8px;color:#746245}.summary{font-size:13px;color:#635d53;line-height:1.55}.step{display:grid;grid-template-columns:34px 1fr;gap:10px;margin:14px 0}.step b{font-size:12px;color:#a18a60}.step h3{font-size:13px;margin:0 0 4px}.step p,.output-side li{font-size:12px;color:#625c53;line-height:1.45}.step span{font-size:11px;color:#8a6d38}.output-side{display:grid;gap:14px}.output-side section{border-bottom:1px solid #eee7dc;padding-bottom:14px}.output-side section:last-child{border-bottom:0}.output-side h3,.signals-panel h3{font-size:13px;margin:0 0 10px}.event{border:1px solid #eee7dc;background:#fffdf9;border-radius:14px;padding:10px;margin-bottom:8px}.event strong{display:block;font-size:12px}.event span{font-size:11px;color:#8a6d38}.event p{font-size:12px;color:#625c53;margin:5px 0 0}pre{max-height:240px;overflow:auto;background:#191816;color:#fffdf8;border-radius:14px;padding:12px;font-size:11px;line-height:1.45}.signal-grid,.library-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}.signal-grid article,.library-grid article{border:1px solid #eee7dc;background:#fffdf9;border-radius:16px;padding:14px}.signal-grid strong,.library-grid strong{font-size:13px}.signal-grid p,.library-grid span{display:block;font-size:12px;color:#70695f;line-height:1.5;margin-top:6px}.empty-state{text-align:center;background:#fff;border:1px dashed #dfd6c8;border-radius:22px;padding:48px}.error{font-size:12px;color:#9d3b2f}
  @media(max-width:1100px){.shell{grid-template-columns:1fr}.rail{position:static;height:auto}.workflow-grid,.output-grid{grid-template-columns:1fr}.topbar{display:grid}.panel-footer{display:grid}.agent-list{max-height:none}}
</style>
