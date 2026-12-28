# One set of commands for people, Claude, hooks and CI.
# Replace each TODO with the command for your stack. A target must fail when its check fails.
.PHONY: setup hooks run check format test e2e security trace guardrails

TODO = @echo "$@: not set up yet, edit the Makefile" >&2; exit 1

setup: hooks ## Install everything from a clean clone
	$(TODO)

hooks: ## Turn on the git hooks in this clone (from /set-up-guardrails)
	@if [ -d .githooks ]; then git config core.hooksPath .githooks && echo "git hooks on"; fi

run: ## Run the app locally with its dependencies
	$(TODO)

check: ## Fast: format, lint, types, unit tests
	$(TODO)

format: ## Format and lint-fix only the given files: make format FILES="src/a.ts src/b.ts"
	$(TODO)

test: ## Integration and contract tests
	$(TODO)

e2e: ## The few journeys that must never break
	$(TODO)

security: ## Secrets, dependencies, code, containers, infrastructure
	$(TODO)

trace: ## Every implemented criterion has a test
	python3 scripts/check_trace.py

guardrails: ## Trigger every guardrail on purpose and check the result
	scripts/guardrails/test-guardrails.sh
