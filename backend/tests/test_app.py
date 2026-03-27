import time


def auth_headers(client):
    response = client.post(
        '/auth/wechat/login',
        json={'code': 'test-login-code', 'nickname': 'test-merchant'},
    )
    assert response.status_code == 200
    token = response.json()['access_token']
    return {'Authorization': f'Bearer {token}'}


def wait_for_task_completion(client, task_id, headers, timeout_seconds=8):
    deadline = time.time() + timeout_seconds
    last_data = None
    while time.time() < deadline:
        task_response = client.get(f'/tasks/{task_id}', headers=headers)
        assert task_response.status_code == 200
        last_data = task_response.json()
        if last_data['status'] in {'succeeded', 'failed'}:
            return last_data
        time.sleep(0.05)
    raise AssertionError(f'Task {task_id} did not finish in time. Last state: {last_data}')


def prepare_knowledge_document(client, headers):
    create_base = client.post(
        '/knowledge-bases',
        headers=headers,
        json={
            'brand_name': 'SkinLab',
            'product_name': 'Barrier Serum',
            'name': 'Barrier Serum Brand Base',
            'kind': 'asset',
            'source_type': 'brand_material',
            'description': 'Shared brand materials for generation tests',
        },
    )
    assert create_base.status_code == 200
    base_id = create_base.json()['knowledge_base']['id']

    upload_response = client.post(
        f'/knowledge-bases/{base_id}/documents',
        headers=headers,
        files=[
            (
                'files',
                (
                    'brief.txt',
                    b'This serum launch brief focuses on commute scenarios, oily-sensitive skin, lightweight recovery texture, and believable comparison cues.',
                    'text/plain',
                ),
            )
        ],
    )
    assert upload_response.status_code == 200
    document_id = upload_response.json()[0]['id']
    assert document_id
    return base_id, document_id


def test_campaign_generation_flow(client):
    headers = auth_headers(client)
    _, document_id = prepare_knowledge_document(client, headers)

    campaign_payload = {
        'brand_name': 'SkinLab',
        'product_name': 'Barrier Serum',
        'core_selling_points': 'Repair barrier, calm redness, lightweight texture',
        'target_audience': '25-35 oily-sensitive office workers',
        'price_band': '199-299 RMB',
        'competitors': 'La Roche-Posay, Winona',
        'marketing_goal': 'Launch awareness, saves, and private-message inquiry',
        'notes': 'Focus on commute and seasonal recovery scenes',
        'knowledge_document_ids': [document_id],
    }

    create_response = client.post('/campaigns', json=campaign_payload, headers=headers)
    assert create_response.status_code == 200
    campaign_id = create_response.json()['id']
    assert create_response.json()['selected_document_count'] == 1

    generate_response = client.post(f'/campaigns/{campaign_id}/generate', headers=headers)
    assert generate_response.status_code == 200
    task_id = generate_response.json()['task_id']

    task_data = wait_for_task_completion(client, task_id, headers)
    assert task_data['status'] == 'succeeded'
    assert task_data['report_id']

    report_id = task_data['report_id']
    report_response = client.get(f'/reports/{report_id}', headers=headers)
    assert report_response.status_code == 200
    report_data = report_response.json()
    payload = report_data['payload']

    assert payload['note_cards']
    assert payload['title_candidates']
    assert payload['input_rewrites']
    assert payload['score_summary']['overall_score'] > 0
    assert payload['grounding_score'] >= 0
    assert payload['retrieval_summary']['total_hits'] >= 1
    assert payload['evidence_by_section']
    assert payload['note_cards'][0]['score_breakdown']['final_score'] > 0

    chat_response = client.post(
        f'/reports/{report_id}/chat',
        headers=headers,
        json={'prompt': 'Adjust the plan for oily-skin commute scenes and add three stronger titles.'},
    )
    assert chat_response.status_code == 200
    assert chat_response.json()['task_type'] == 'followup_report'

    followup_task = wait_for_task_completion(client, chat_response.json()['task_id'], headers)
    assert followup_task['status'] == 'succeeded'
    assert followup_task['result_payload']['version_id']
    assert followup_task['result_payload']['answer'].startswith('- ')

    updated_report = client.get(f'/reports/{report_id}', headers=headers)
    assert updated_report.status_code == 200
    assert len(updated_report.json()['chat_messages']) >= 2

    history_response = client.get('/reports/history', headers=headers)
    assert history_response.status_code == 200
    assert len(history_response.json()['items']) == 1


def test_campaign_validation(client):
    headers = auth_headers(client)
    response = client.post(
        '/campaigns',
        headers=headers,
        json={
            'brand_name': 'SkinLab',
            'product_name': 'Barrier Serum',
        },
    )
    assert response.status_code == 422