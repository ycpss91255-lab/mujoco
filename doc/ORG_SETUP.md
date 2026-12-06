# Organization setup

## Repository merge settings

Run these commands as a repository administrator after the repository exists.

```bash
gh api --method PATCH repos/ycpss91255-lab/mujoco \
  -F allow_squash_merge=false \
  -F allow_rebase_merge=false \
  -F allow_merge_commit=true \
  -F allow_auto_merge=true \
  -F delete_branch_on_merge=true
gh api repos/ycpss91255-lab/mujoco \
  --jq '{allow_squash_merge, allow_rebase_merge, allow_merge_commit, allow_auto_merge, delete_branch_on_merge}'
```

## Main merge queue

Add this entry under `repos:` in the organization’s `.github/rulesets.yaml`.
It uses the shared `main merge queue` template and the same check and merge
method as the `base` entry.

```yaml
  mujoco:
    merge_method: MERGE
    required_checks: [ci-rollup]
    allowed_merge_methods: [merge]
    review_thread_resolution: true
```

From the organization’s `.github` checkout, validate and synchronize the rule.

```bash
bash script/sync-rulesets.sh --validate
bash script/sync-rulesets.sh --dry-run --repo mujoco
bash script/sync-rulesets.sh --apply --repo mujoco
```

The dry run reports configuration drift with a nonzero exit status.

## Topics

Proposed entry under `repos:` in `.github/topics.yaml`, using its existing
allowed topics.

```yaml
  mujoco:
    [environment, docker, ros2, jazzy, simulator]
```

## Release tags

Apply this repository ruleset after a successful main build has produced
the base build worker’s `call-docker-build / docker-build` check.
The tag ruleset uses the GitHub Actions integration ID from the organization’s
merge queue template. Tag a commit that already has the required check.
For an existing ruleset with this name, update it with
`gh api --method PUT repos/ycpss91255-lab/mujoco/rulesets/RULESET_ID --input -`
and the same JSON payload. See the [ruleset API](https://docs.github.com/en/rest/repos/rules#create-a-repository-ruleset).

```bash
gh api --method POST repos/ycpss91255-lab/mujoco/rulesets --input - <<'JSON'
{
  "name": "Require CI for release tags",
  "target": "tag",
  "enforcement": "active",
  "bypass_actors": [],
  "conditions": {
    "ref_name": {
      "include": ["refs/tags/v*"],
      "exclude": []
    }
  },
  "rules": [
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": false,
        "required_status_checks": [
          {
            "context": "call-docker-build / docker-build",
            "integration_id": 15368
          }
        ]
      }
    }
  ]
}
JSON
```

## PR demo video

The demo job records the bundled pendulum with MuJoCo's offscreen renderer
by default. Set the repository variable DEMO_VIEWER_IMAGE to a version-pinned
viewer image after browser integration is verified.

The job uses GitHub CLI 2.99.0 or newer to attach the MP4. It updates one
marked demo comment and stores the MP4 and GIF as workflow artifacts. If
GitHub rejects the workflow token for media uploads, configure
DEMO_VIDEO_TOKEN with repository write access. Keep the same upload identity
for subsequent comments. Upload errors fail the job and PR rollup.

Apply the merge queue ruleset after the ci-rollup check exists.
