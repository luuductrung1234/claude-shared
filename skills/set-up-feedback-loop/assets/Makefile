# One set of commands for people, Claude, hooks and CI.
# Replace each TODO with the command for your stack. A target must fail when its check fails.
.PHONY: setup run check test e2e security trace

TODO = @echo "$@: not set up yet, edit the Makefile" >&2; exit 1

setup: ## Install everything from a clean clone
	$(TODO)

run: ## Run the app locally with its dependencies
	$(TODO)

check: ## Fast: format, lint, types, unit tests
	$(TODO)

test: ## Integration and contract tests
	$(TODO)

e2e: ## The few journeys that must never break
	$(TODO)

security: ## Secrets, dependencies, code, containers, infrastructure
	$(TODO)

trace: ## Every implemented criterion has a test
	python3 scripts/check_trace.py
