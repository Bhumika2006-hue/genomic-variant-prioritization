from pathlib import Path


def test_repository_uses_only_the_dedicated_locus_root_for_workspace_data():
    source = Path("services/orchestrator/app/repository.py").read_text()
    assert 'NAMESPACE = "variant-prioritization"' in source
    assert 'self.client.collection("locus").document(self.NAMESPACE).collection("workspaces")' in source
    assert 'self.client.collection("workspaces")' not in source
    assert 'self.client.collection_group("members")' not in source
