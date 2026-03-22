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
    assert 'navKnowledge' in response.text
    assert 'feedbackCreateLabel' in response.text


def test_demo_page_has_knowledge_picker_modal(client):
    response = client.get('/demo')
    assert response.status_code == 200
    assert 'id="knowledge-picker-modal"' in response.text
    assert 'id="knowledge-base-list"' in response.text


def test_demo_config_has_no_question_mark_placeholders(client):
    response = client.get('/demo-assets/demo-config.js')
    assert response.status_code == 200
    assert '????' not in response.text
    assert '小红书新品种草策划 Agent' in response.text
    assert '知识库管理' in response.text