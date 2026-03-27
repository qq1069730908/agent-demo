import re


ACTIVE_FRONTEND_ASSETS = [
    'app.js',
    'demo-runtime-v2.js',
    'demo-campaign-render.js',
    'demo-knowledge-render.js',
    'demo-report-render.js',
]

JS_STRING_LITERAL_RE = re.compile(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"", re.S)


def test_demo_page_served(client):
    response = client.get('/demo')
    assert response.status_code == 200
    assert 'data-route="knowledge"' in response.text
    assert '/demo-assets/app.js' in response.text


def test_local_workspace_can_access_campaign_api_without_login(client):
    response = client.post(
        '/campaigns',
        json={
            'brand_name': 'SkinLab',
            'product_name': 'Barrier Serum',
            'core_selling_points': 'Repair barrier, light texture, calm redness',
            'target_audience': 'Office women with oily-sensitive skin',
            'price_band': '199-299',
            'competitors': 'La Roche-Posay, Winona',
            'marketing_goal': 'Drive saves and search traffic for launch',
            'notes': 'Focus on commuting and seasonal sensitivity scenarios',
            'knowledge_document_ids': [],
        },
    )
    assert response.status_code == 200
    assert response.json()['brand_name'] == 'SkinLab'


def test_demo_js_has_no_question_mark_placeholders(client):
    response = client.get('/demo-assets/app.js')
    assert response.status_code == 200
    assert '????' not in response.text
    assert 'createCopyRuntime' in response.text
    assert 'feedbackCreateLabel' in response.text


def test_demo_page_has_knowledge_picker_modal(client):
    response = client.get('/demo')
    assert response.status_code == 200
    assert 'id="knowledge-picker-modal"' in response.text
    assert 'id="knowledge-base-list"' in response.text
    assert 'id="task-retry-btn"' in response.text
    assert 'id="report-export-md-btn"' in response.text
    assert 'id="report-export-pdf-btn"' in response.text
    assert 'id="report-export-brief-btn"' in response.text


def test_demo_copy_module_exports_runtime_and_seed_data(client):
    response = client.get('/demo-assets/demo-copy.js')
    assert response.status_code == 200
    assert 'export const TEXT' in response.text
    assert 'export const DEFAULT_DEMO' in response.text
    assert 'createCopyRuntime' in response.text
    assert 'campaignDocMeta' in response.text
    assert 'reportAllNoteCardsSummary' in response.text


def test_demo_config_reexports_copy_runtime(client):
    response = client.get('/demo-assets/demo-config.js')
    assert response.status_code == 200
    assert '????' not in response.text
    assert './demo-copy.js?v=20260324i' in response.text
    assert 'createCopyRuntime' in response.text


def test_demo_frontend_active_assets_have_no_inlined_copy(client):
    for asset in ACTIVE_FRONTEND_ASSETS:
        response = client.get(f'/demo-assets/{asset}')
        assert response.status_code == 200
        assert '????' not in response.text, asset
        assert not re.search(r'[\u4e00-\u9fff]', response.text), asset
        literals = JS_STRING_LITERAL_RE.findall(response.text)
        assert not any('\\u' in literal for literal in literals), asset

    page_response = client.get('/demo')
    assert page_response.status_code == 200
    assert '????' not in page_response.text
    assert not re.search(r'[\u4e00-\u9fff]', page_response.text)
    assert 'data-placeholder="campaignDocSearchPlaceholder"' in page_response.text
    assert 'data-aria-label="modalClose"' in page_response.text


def test_demo_router_module_exports_route_helpers(client):
    response = client.get('/demo-assets/demo-router.js')
    assert response.status_code == 200
    assert 'export function readRouteState' in response.text
    assert 'export function resolveReportTab' in response.text
    assert 'export function navigateToRoute' in response.text


def test_demo_view_state_module_exports_state_helpers(client):
    response = client.get('/demo-assets/demo-view-state.js')
    assert response.status_code == 200
    assert 'export function createViewState' in response.text
    assert 'export function getRouteParam' in response.text
    assert 'export function hasOpenModal' in response.text
    assert 'export function getActiveReportTab' in response.text
    assert 'export function getReportCardsPage' in response.text


def test_demo_runtime_uses_split_view_state_modules(client):
    response = client.get('/demo-assets/demo-runtime-v2.js')
    assert response.status_code == 200
    assert './demo-view-state.js' in response.text
    assert './demo-router.js' in response.text
    assert './demo-ui-render.js' in response.text
    assert './demo-knowledge-page.js' in response.text
    assert './demo-report-page.js' in response.text
    assert './demo-followup-page.js' in response.text
    assert './demo-campaign-page.js' in response.text
    assert './demo-knowledge-render.js' in response.text
    assert './demo-campaign-render.js' in response.text
    assert './demo-report-render.js' in response.text
    assert 'createCopyRuntime' in response.text
    assert 'currentRoute:' not in response.text
    assert 'reportCardsPage:' not in response.text
    assert 'function renderKnowledgeBaseList(' not in response.text
    assert 'function renderCampaignFilters(' not in response.text
    assert 'function renderReport(' not in response.text
    assert 'handleReportExport(' in response.text
    assert 'requestBlob(' in response.text
    assert '????' not in response.text


def test_demo_page_route_modules_export_handlers(client):
    report_response = client.get('/demo-assets/demo-report-page.js')
    assert report_response.status_code == 200
    assert 'export async function handleReportRoute' in report_response.text
    assert 'export function getRouteReportId' in report_response.text

    knowledge_response = client.get('/demo-assets/demo-knowledge-page.js')
    assert knowledge_response.status_code == 200
    assert 'export async function handleKnowledgeRoute' in knowledge_response.text
    assert 'export function resetKnowledgeSelection' in knowledge_response.text

    followup_response = client.get('/demo-assets/demo-followup-page.js')
    assert followup_response.status_code == 200
    assert 'export async function handleFollowupRoute' in followup_response.text

    campaign_response = client.get('/demo-assets/demo-campaign-page.js')
    assert campaign_response.status_code == 200
    assert 'export function openCampaignPickerModal' in campaign_response.text
    assert 'export function closeCampaignPickerModal' in campaign_response.text


def test_demo_page_render_modules_export_creators(client):
    knowledge_render_response = client.get('/demo-assets/demo-knowledge-render.js')
    assert knowledge_render_response.status_code == 200
    assert 'export function createKnowledgeRenderer' in knowledge_render_response.text
    assert 't,' in knowledge_render_response.text
    assert 't, format })' in knowledge_render_response.text

    campaign_render_response = client.get('/demo-assets/demo-campaign-render.js')
    assert campaign_render_response.status_code == 200
    assert 'export function createCampaignRenderer' in campaign_render_response.text
    assert 't,' in campaign_render_response.text
    assert 't, format })' in campaign_render_response.text

    report_render_response = client.get('/demo-assets/demo-report-render.js')
    assert report_render_response.status_code == 200
    assert 'export function createReportRenderer' in report_render_response.text
    assert 'REPORT_CARDS_PER_PAGE' not in report_render_response.text
    assert 'name="adopted"' in report_render_response.text
    assert 'name="selected_note_card_key"' in report_render_response.text
    assert 'runtimePanelTitle' in report_render_response.text
    assert 't,' in report_render_response.text
    assert 'format,' in report_render_response.text
