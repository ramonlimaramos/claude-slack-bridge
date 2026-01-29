# Auto-Publish Preset-Generated Playbooks

## Problem Statement
Playbooks created through the preset generation flow (onboarding/generate-playbooks endpoint) are saved with status="draft" in the playbook_version table. This causes the GET /{key}/versions/current endpoint to return 404 NOT_FOUND because it only returns versions with status="published".

## Root Cause
The flow creates a draft version but never publishes it:
1. `create_playbook()` is called (src/divergence/services/playbooks.py:326)
2. It creates a draft version with empty policies/procedures (src/divergence/services/playbook_versions.py:148-157)
3. Policies and procedures are created AFTER the playbook
4. The draft version is never updated or published

## Solution Approach
**Modified from original plan based on feature-planner-divergence review:**

Instead of adding auto-publish to `create_playbook()`, we will:
1. Let `create_playbook()` continue creating drafts as before
2. After all policies and procedures are created in `create_playbook_with_components`, update the draft's version_data
3. Call `publish_playbook_version()` to publish the complete playbook

This avoids the validation error where `publish_playbook_version()` requires at least one policy and one procedure.

## Implementation Steps

### Step 1: Modify create_playbook_with_components.py
**File:** `src/divergence/agents/playbook_manager/tools/create_playbook_with_components.py`

After creating all policies and procedures (around line 149), add code to:
1. Query the draft version that was created
2. Update its version_data to include the newly created policies and procedures
3. Call `publish_playbook_version()` to publish it

**Pseudocode:**
```python
# After line 149 (after all policies are created)
if not configuration.dry_run:
    # Update draft version with policies/procedures and publish
    async with async_session() as session:
        # Get the draft version
        from divergence.services.playbook_versions import (
            get_playbook_version,
            publish_playbook_version,
        )

        # Query draft
        draft = await get_playbook_version(
            session, playbook_key, agent_uid, status="draft"
        )

        if draft:
            # Update version_data with created policies/procedures
            version_data = draft["data"]
            version_data["policies"] = [policy data from created components]
            version_data["procedures"] = [procedure data from created components]

            # Publish the version
            await publish_playbook_version(
                session,
                playbook_key,
                agent_uid,
                version_number=draft["version_number"],
                user_uid=None,  # system-generated
            )
            await session.commit()
```

### Step 2: Handle Errors Gracefully
If publishing fails, log the error but don't fail the entire operation. The playbook still exists as a draft and can be manually published.

### Step 3: Add Tests
**File:** `tests/unit_tests/agents/playbook_manager/tools/test_create_playbook_with_components.py`

Add tests:
1. `test_create_playbook_with_components_publishes_version` - verify published status
2. `test_create_playbook_with_components_dry_run_does_not_publish` - verify dry run behavior
3. `test_get_current_version_returns_preset_playbook` - integration test

## Files to Modify
1. `src/divergence/agents/playbook_manager/tools/create_playbook_with_components.py` (primary changes)
2. `tests/unit_tests/agents/playbook_manager/tools/test_create_playbook_with_components.py` (tests)

## Risk Mitigation
- **Backward Compatible**: Existing manual playbook creation is unchanged
- **Graceful Degradation**: If publish fails, playbook exists as draft
- **Transaction Safety**: Use separate session for publish to avoid conflicts
- **Validation**: `publish_playbook_version()` will validate the complete playbook

## Testing Strategy
1. Unit tests for the modified tool
2. Integration test: create playbook via preset → verify GET /versions/current returns 200
3. Manual test: Run generate-playbooks endpoint and verify playbook is published

## Success Criteria
- [ ] Playbooks created via preset generation have status="published"
- [ ] GET /{key}/versions/current returns 200 for preset playbooks
- [ ] Existing manual playbook creation flows unchanged
- [ ] Tests pass
- [ ] No errors in background worker logs
