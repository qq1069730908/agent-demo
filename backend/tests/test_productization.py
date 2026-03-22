import json
import time
from pathlib import Path

from app.core.database import SessionLocal
from app.db.models import GenerationTask
from app.services.evaluation import EvaluationService


def auth_headers(client):
    response = client.post(
        '/auth/wechat/login',
        json={'code': 'product-login-code', 'nickname': 'product-tester'},
    )
    assert response.status_code == 200
    token = response.json()['access_token']
    return {'Authorization': f'Bearer {token}'}


def wait_for_task_completion(client, task_id, headers, timeout_seconds=5):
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


def _campaign_payload(document_ids=None):
    payload = {
        'brand_name': 'SkinLab',
        'product_name': 'Barrier Serum',
        'core_selling_points': 'Repair barrier, calm redness, lightweight texture',
        'target_audience': '25-35 oily-sensitive office workers',
        'price_band': '199-299 RMB',
        'competitors': 'La Roche-Posay, Winona',
        'marketing_goal': 'Launch awareness, saves, and private-message inquiry',
        'notes': 'Focus on commute and seasonal recovery scenes',
    }
    if document_ids is not None:
        payload['knowledge_document_ids'] = document_ids
    return payload


def create_knowledge_base(client, headers, name, description='Shared knowledge base for tests'):
    response = client.post(
        '/knowledge-bases',
        headers=headers,
        json={
            'brand_name': 'SkinLab',
            'product_name': 'Barrier Serum',
            'name': name,
            'kind': 'asset',
            'source_type': 'brand_material',
            'description': description,
        },
    )
    assert response.status_code == 200
    return response.json()['knowledge_base']['id']


def test_knowledge_base_can_create_with_name_only(client):
    headers = auth_headers(client)
    response = client.post(
        '/knowledge-bases',
        headers=headers,
        json={'name': '防晒乳测试知识库'},
    )
    assert response.status_code == 200
    data = response.json()['knowledge_base']
    assert data['name'] == '防晒乳测试知识库'
    assert data['brand_name'] is None
    assert data['product_name'] is None


def upload_doc(client, headers, base_id, file_name, text):
    response = client.post(
        f'/knowledge-bases/{base_id}/documents',
        headers=headers,
        files=[('files', (file_name, text.encode('utf-8'), 'text/plain'))],
    )
    assert response.status_code == 200
    return response.json()[0]


def test_task_logs_versions_feedback_export_and_delete(client):
    headers = auth_headers(client)
    base_id = create_knowledge_base(client, headers, 'Barrier Serum Shared Base')
    shared_doc = upload_doc(
        client,
        headers,
        base_id,
        'playbook.txt',
        'Oily-sensitive commuters care about lightweight repair, believable comparisons, and comment-area interaction cues.',
    )

    campaign_response = client.post('/campaigns', json=_campaign_payload([shared_doc['id']]), headers=headers)
    assert campaign_response.status_code == 200
    campaign_id = campaign_response.json()['id']

    upload_response = client.post(
        f'/campaigns/{campaign_id}/assets',
        headers=headers,
        files=[
            (
                'files',
                (
                    'brief.txt',
                    'This private asset reinforces commute scenes, barrier repair texture, and believable comparison cues.'.encode('utf-8'),
                    'text/plain',
                ),
            )
        ],
    )
    assert upload_response.status_code == 200
    private_doc_id = upload_response.json()[0]['knowledge_document_id']
    assert private_doc_id

    generate_response = client.post(f'/campaigns/{campaign_id}/generate', headers=headers)
    assert generate_response.status_code == 200
    task_id = generate_response.json()['task_id']
    task_data = wait_for_task_completion(client, task_id, headers)
    assert task_data['status'] == 'succeeded'
    assert task_data['logs']
    assert task_data['duration_ms'] is not None
    assert any(item['event_type'] == 'completed' for item in task_data['logs'])

    report_id = task_data['report_id']
    report_response = client.get(f'/reports/{report_id}', headers=headers)
    assert report_response.status_code == 200
    report_data = report_response.json()
    assert report_data['version_count'] == 1
    assert report_data['latest_version_id']
    assert report_data['payload']['evidence_by_section']

    chat_response = client.post(
        f'/reports/{report_id}/chat',
        headers=headers,
        json={'prompt': 'Improve the plan for oily-skin commute scenarios and add three stronger titles.'},
    )
    assert chat_response.status_code == 200
    followup_version_id = chat_response.json()['version_id']
    assert followup_version_id

    versions_response = client.get(f'/reports/{report_id}/versions', headers=headers)
    assert versions_response.status_code == 200
    assert len(versions_response.json()['items']) == 2

    payload = report_response.json()['payload']
    payload['summary'] = payload['summary'] + ' Manual edited version.'
    create_version_response = client.post(
        f'/reports/{report_id}/versions',
        headers=headers,
        json={
            'source_type': 'edited',
            'title': report_response.json()['title'],
            'payload': payload,
            'editor_note': 'Manual summary adjustment',
        },
    )
    assert create_version_response.status_code == 200
    assert create_version_response.json()['version_no'] == 3

    feedback_response = client.post(
        f'/reports/{report_id}/feedback',
        headers=headers,
        json={
            'target_type': 'note_card',
            'target_key': 'note_cards[0]',
            'rating': 'useful',
            'comment': 'This card is close to ready for an operator handoff.',
            'version_id': followup_version_id,
        },
    )
    assert feedback_response.status_code == 200
    assert feedback_response.json()['summary']['useful'] == 1

    feedback_list_response = client.get(f'/reports/{report_id}/feedback', headers=headers)
    assert feedback_list_response.status_code == 200
    assert feedback_list_response.json()['summary']['useful'] == 1

    export_response = client.get(f'/reports/{report_id}/export?format=json', headers=headers)
    assert export_response.status_code == 200
    assert export_response.headers['content-disposition'].endswith('.json"')
    exported = json.loads(export_response.content.decode('utf-8'))
    assert exported['title'] == report_response.json()['title']

    updated_report = client.get(f'/reports/{report_id}', headers=headers).json()
    assert updated_report['version_count'] == 3
    assert updated_report['payload']['feedback_summary']['useful'] == 1

    delete_response = client.delete(f'/reports/{report_id}', headers=headers)
    assert delete_response.status_code == 200
    assert delete_response.json()['status'] == 'deleted'

    assert client.get(f'/reports/{report_id}', headers=headers).status_code == 404
    assert client.get(f'/tasks/{task_id}', headers=headers).status_code == 404
    history_after_delete = client.get('/reports/history', headers=headers)
    assert history_after_delete.status_code == 200
    assert history_after_delete.json()['items'] == []

    shared_search = client.get('/knowledge-documents/search', headers=headers, params={'keyword': 'playbook'})
    assert shared_search.status_code == 200
    assert any(item['id'] == shared_doc['id'] for item in shared_search.json()['items'])

    private_search = client.get('/knowledge-documents/search', headers=headers, params={'keyword': 'brief'})
    assert private_search.status_code == 200
    assert all(item['id'] != private_doc_id for item in private_search.json()['items'])


def test_delete_report_survives_cleanup_failures(client, monkeypatch):
    headers = auth_headers(client)
    base_id = create_knowledge_base(client, headers, 'Cleanup Guard Base')
    shared_doc = upload_doc(
        client,
        headers,
        base_id,
        'cleanup.txt',
        'Cleanup guard materials for delete-route resilience.',
    )

    campaign_response = client.post('/campaigns', json=_campaign_payload([shared_doc['id']]), headers=headers)
    assert campaign_response.status_code == 200
    campaign_id = campaign_response.json()['id']

    generate_response = client.post(f'/campaigns/{campaign_id}/generate', headers=headers)
    assert generate_response.status_code == 200
    task_id = generate_response.json()['task_id']
    task_data = wait_for_task_completion(client, task_id, headers)
    assert task_data['status'] == 'succeeded'
    report_id = task_data['report_id']

    from app.api.routers import reports as reports_router

    monkeypatch.setattr(reports_router.knowledge_indexer, 'delete_documents', lambda documents: (_ for _ in ()).throw(RuntimeError('index delete failed')))
    monkeypatch.setattr(reports_router.storage_service, 'delete_paths', lambda paths: (_ for _ in ()).throw(RuntimeError('storage delete failed')))

    delete_response = client.delete(f'/reports/{report_id}', headers=headers)
    assert delete_response.status_code == 200
    assert delete_response.json()['status'] == 'deleted'
    assert client.get(f'/reports/{report_id}', headers=headers).status_code == 404


def test_delete_knowledge_base_removes_documents_and_files(client):
    headers = auth_headers(client)
    base_id = create_knowledge_base(client, headers, 'Delete Base', 'Delete me completely')
    document = upload_doc(client, headers, base_id, 'delete-me.txt', 'Delete me once the knowledge base is removed.')

    folder_response = client.post(
        f'/knowledge-bases/{base_id}/folders',
        headers=headers,
        json={'name': 'Delete Folder'},
    )
    assert folder_response.status_code == 200
    folder_id = folder_response.json()['id']

    tag_response = client.post(
        f'/knowledge-bases/{base_id}/tags',
        headers=headers,
        json={'name': 'DeleteTag'},
    )
    assert tag_response.status_code == 200
    tag_id = tag_response.json()['id']

    update_doc = client.patch(
        f'/knowledge-documents/{document["id"]}',
        headers=headers,
        json={'folder_id': folder_id, 'tag_ids': [tag_id], 'is_active': True},
    )
    assert update_doc.status_code == 200
    source_path = Path(update_doc.json()['source_id'])
    assert source_path.exists()

    delete_response = client.delete(f'/knowledge-bases/{base_id}', headers=headers)
    assert delete_response.status_code == 200
    assert delete_response.json()['status'] == 'deleted'
    assert not source_path.exists()

    tree = client.get('/knowledge-bases/tree', headers=headers)
    assert tree.status_code == 200
    assert all(item['knowledge_base']['id'] != base_id for item in tree.json()['items'])

    search = client.get('/knowledge-documents/search', headers=headers, params={'keyword': 'delete-me'})
    assert search.status_code == 200
    assert all(item['knowledge_base_id'] != base_id for item in search.json()['items'])


def test_delete_knowledge_base_blocks_running_tasks(client):
    login = client.post(
        '/auth/wechat/login',
        json={'code': 'busy-delete-code', 'nickname': 'busy-delete-user'},
    )
    assert login.status_code == 200
    user_id = login.json()['user']['id']
    headers = {'Authorization': f"Bearer {login.json()['access_token']}"}

    base_id = create_knowledge_base(client, headers, 'Busy Base')
    document = upload_doc(client, headers, base_id, 'busy.txt', 'Busy knowledge base doc for running task guard.')

    campaign_response = client.post('/campaigns', json=_campaign_payload([document['id']]), headers=headers)
    assert campaign_response.status_code == 200
    campaign_id = campaign_response.json()['id']

    db = SessionLocal()
    try:
        task = GenerationTask(campaign_id=campaign_id, user_id=user_id, status='queued', current_stage='queued')
        db.add(task)
        db.commit()
    finally:
        db.close()

    delete_response = client.delete(f'/knowledge-bases/{base_id}', headers=headers)
    assert delete_response.status_code == 409
    assert 'running task' in delete_response.json()['detail']


def test_knowledge_base_tree_folder_tag_search_and_cross_base_selection(client):
    headers = auth_headers(client)
    base_a = create_knowledge_base(client, headers, 'Brand Base A')
    base_b = create_knowledge_base(client, headers, 'Brand Base B')

    folder_response = client.post(
        f'/knowledge-bases/{base_a}/folders',
        headers=headers,
        json={'name': 'Scene Materials'},
    )
    assert folder_response.status_code == 200
    folder_id = folder_response.json()['id']

    child_folder_response = client.post(
        f'/knowledge-bases/{base_a}/folders',
        headers=headers,
        json={'name': 'Commute Slice', 'parent_id': folder_id},
    )
    assert child_folder_response.status_code == 200
    child_folder_id = child_folder_response.json()['id']

    tag_response = client.post(
        f'/knowledge-bases/{base_a}/tags',
        headers=headers,
        json={'name': 'Commute'},
    )
    assert tag_response.status_code == 200
    tag_id = tag_response.json()['id']

    doc_a = upload_doc(client, headers, base_a, 'commute.txt', 'Commute maintenance needs lightweight repair, calmness, and real test angles.')
    doc_b = upload_doc(client, headers, base_b, 'compare.txt', 'Users compare texture, price band, and stability under sensitive conditions.')

    patch_doc = client.patch(
        f'/knowledge-documents/{doc_a["id"]}',
        headers=headers,
        json={'folder_id': child_folder_id, 'tag_ids': [tag_id], 'is_active': True},
    )
    assert patch_doc.status_code == 200
    assert patch_doc.json()['folder_id'] == child_folder_id
    assert patch_doc.json()['tags'][0]['id'] == tag_id

    tree_response = client.get('/knowledge-bases/tree', headers=headers)
    assert tree_response.status_code == 200
    tree_items = tree_response.json()['items']
    base_a_item = next(item for item in tree_items if item['knowledge_base']['id'] == base_a)
    assert base_a_item['folders']
    assert base_a_item['tags']

    search_response = client.get(
        '/knowledge-documents/search',
        headers=headers,
        params=[('knowledge_base_ids', base_a), ('folder_ids', child_folder_id), ('tag_ids', tag_id)],
    )
    assert search_response.status_code == 200
    assert [item['id'] for item in search_response.json()['items']] == [doc_a['id']]

    preview_response = client.post(
        f'/knowledge-bases/{base_a}/preview',
        headers=headers,
        json={'query': 'commute maintenance lightweight', 'stage': 'angles_titles', 'limit': 3},
    )
    assert preview_response.status_code == 200
    assert preview_response.json()['preview']['items']

    toggle_response = client.post(
        f'/knowledge-bases/{base_a}/toggle',
        headers=headers,
        json={'is_active': False},
    )
    assert toggle_response.status_code == 200
    assert toggle_response.json()['knowledge_base']['is_active'] is False

    inactive_search = client.get(
        '/knowledge-documents/search',
        headers=headers,
        params=[('knowledge_base_ids', base_a)],
    )
    assert inactive_search.status_code == 200
    assert inactive_search.json()['items'] == []

    include_inactive_search = client.get(
        '/knowledge-documents/search',
        headers=headers,
        params=[('knowledge_base_ids', base_a), ('active_only', 'false')],
    )
    assert include_inactive_search.status_code == 200
    assert any(item['id'] == doc_a['id'] for item in include_inactive_search.json()['items'])

    reindex_response = client.post(f'/knowledge-bases/{base_a}/reindex', headers=headers)
    assert reindex_response.status_code == 200
    assert reindex_response.json()['document_count'] >= 1

    reactivate_response = client.post(
        f'/knowledge-bases/{base_a}/toggle',
        headers=headers,
        json={'is_active': True},
    )
    assert reactivate_response.status_code == 200
    assert reactivate_response.json()['knowledge_base']['is_active'] is True

    campaign_response = client.post(
        '/campaigns',
        headers=headers,
        json=_campaign_payload([doc_a['id'], doc_b['id']]),
    )
    assert campaign_response.status_code == 200
    assert campaign_response.json()['selected_document_count'] == 2


def test_evaluation_service_outputs_summary():
    workspace = Path('backend/tests/.tmp-evaluation')
    if workspace.exists():
        import shutil
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    dataset_path = workspace / 'evaluation-dataset.json'
    dataset_path.write_text(
        json.dumps(
            [
                {
                    'name': 'rich-assets',
                    'campaign': _campaign_payload(),
                    'asset_texts': ['oily-sensitive commuters care about lightweight barrier repair and believable comparison cues'],
                },
                {
                    'name': 'low-assets',
                    'campaign': {**_campaign_payload(), 'notes': 'keep it conservative when evidence is thin'},
                    'asset_texts': [],
                },
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding='utf-8',
    )

    service = EvaluationService()
    result = service.evaluate_dataset(dataset_path, workspace / 'evaluation-output')

    assert result.output_json.exists()
    assert result.output_markdown.exists()
    assert result.summary['scenario_count'] == 2
    assert result.summary['avg_overall_score'] >= 0