.DEFAULT_GOAL := check-analysis

# Keep generated files and dependencies local to the project.
PYTHON ?= python3
UV ?= uv
CXX ?= c++
CXXFLAGS ?= -O2 -Wall -Wextra -Wpedantic -Werror
CPPFLAGS += -I"$(CURDIR)/numerics" -I"$(CURDIR)/.native-env/include/eigen3"
# Pass the actual CLI flags as a single macro argument.
CPPFLAGS += '-DPHK_BUILD_FLAGS="$(CXXFLAGS)"'
NATIVE_BUILD_DIR := .build/numerics
# Open the bundled examples by default and keep new experiments under output/.
DEFORMATION_DATA ?= examples/deformation
ENERGY_FLOW_DATA ?= examples/scholtes-flow
DEFORMATION_OUTPUT ?= output/analysis/deformation-local
ENERGY_FLOW_OUTPUT ?= output/analysis/energy-flow-local
MULTISTART_OUTPUT ?= output/analysis/multistart-local
NUMERICAL_STUDY_OUTPUT ?= output/analysis/numerical-study-local
DASHBOARD_PORT ?= 8501
DEFORMATION_POINTS ?= 64
DEFORMATION_FRAMES ?= 21
ENERGY_FLOW_POINTS ?= 32
ENERGY_FLOW_FRAMES ?= 21
ENERGY_FLOW_STEPS ?= 5
ENERGY_FLOW_MODEL ?= scholtes
ENERGY_FLOW_EXPONENT ?= 2
MULTISTART_POINTS ?= 32
MULTISTART_STARTS ?= 3
MULTISTART_FRAMES ?= 9
MULTISTART_STEPS ?= 2

.PHONY: python-setup analysis-setup dashboard-setup quality-setup security-setup hooks-setup format format-check native-deps numerics knot-deformation knot-energy-flow multistart numerical-study repository-report check-report docs-figures dashboard check-code check-native check-analysis check-dashboard check-sanitizers check-security clean

python-setup: analysis-setup

native-deps:
	sh scripts/setup-eigen.sh
	@if [ "$$(uname -s)" = Darwin ]; then sh scripts/setup-native-deps.sh; fi

analysis-setup: native-deps
	sh scripts/analysis-env.sh $(UV) sync --locked --inexact --group analysis --python "$(PYTHON)"

dashboard-setup:
	UV_CACHE_DIR="$(CURDIR)/.cache/uv" UV_PYTHON_DOWNLOADS=never $(UV) sync --locked --inexact --group dashboard --python "$(PYTHON)"

quality-setup:
	UV_CACHE_DIR="$(CURDIR)/.cache/uv" UV_PYTHON_DOWNLOADS=never $(UV) sync --locked --inexact --group quality --python "$(PYTHON)"

security-setup:
	UV_CACHE_DIR="$(CURDIR)/.cache/uv" UV_PYTHON_DOWNLOADS=never $(UV) sync --locked --inexact --all-groups --python "$(PYTHON)"

# Keep hooks and caches local without changing global Git settings.
hooks-setup: quality-setup
	git config core.hooksPath .githooks
	PRE_COMMIT_HOME="$(CURDIR)/.cache/pre-commit" .venv/bin/pre-commit install-hooks

format: quality-setup
	sh scripts/format-code.sh

format-check: quality-setup
	PRE_COMMIT_HOME="$(CURDIR)/.cache/pre-commit" .venv/bin/pre-commit run --all-files

KNOT_ENERGY_FLOW_LIBRARY_SOURCES := $(filter-out \
	numerics/knot_energy_flow/linear_deformation.cpp, \
	$(wildcard numerics/knot_energy_flow/*.cpp))
KNOT_ENERGY_FLOW_SOURCES := numerics/cli/knot-energy-flow.cpp $(KNOT_ENERGY_FLOW_LIBRARY_SOURCES)
KNOT_ENERGY_FLOW_HEADERS := $(wildcard numerics/knot_energy_flow/*.hpp)
KNOT_DEFORMATION_SOURCES := \
	numerics/cli/knot-deformation.cpp \
	numerics/knot_energy_flow/closed_polygon.cpp \
	numerics/knot_energy_flow/curve_sampling.cpp \
	numerics/knot_energy_flow/geometry.cpp \
	numerics/knot_energy_flow/knot_curve.cpp \
	numerics/knot_energy_flow/linear_deformation.cpp
NUMERICS_BINARIES := \
	$(NATIVE_BUILD_DIR)/sample-circle \
	$(NATIVE_BUILD_DIR)/knot-deformation \
	$(NATIVE_BUILD_DIR)/knot-energy-flow \
	$(NATIVE_BUILD_DIR)/knot-resample-polygon \
	$(NATIVE_BUILD_DIR)/knot-shape-distance \
	$(NATIVE_BUILD_DIR)/geometry-check \
	$(NATIVE_BUILD_DIR)/knot-input-check \
	$(NATIVE_BUILD_DIR)/knot-energy-check

numerics: $(NUMERICS_BINARIES)

$(NATIVE_BUILD_DIR)/sample-circle: numerics/cli/sample-circle.cpp
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 $< $(LDFLAGS) -o "$@"

$(NATIVE_BUILD_DIR)/knot-deformation: $(KNOT_DEFORMATION_SOURCES) $(KNOT_ENERGY_FLOW_HEADERS) | native-deps
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 $(KNOT_DEFORMATION_SOURCES) $(LDFLAGS) -o "$@"

$(NATIVE_BUILD_DIR)/knot-energy-flow: $(KNOT_ENERGY_FLOW_SOURCES) $(KNOT_ENERGY_FLOW_HEADERS) | native-deps
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 $(KNOT_ENERGY_FLOW_SOURCES) $(LDFLAGS) -o "$@"

$(NATIVE_BUILD_DIR)/knot-shape-distance: \
	numerics/cli/knot-shape-distance.cpp \
	numerics/knot_energy_flow/closed_polygon.cpp \
	numerics/knot_energy_flow/geometry.cpp \
	numerics/knot_energy_flow/polygon_io.cpp \
	numerics/knot_energy_flow/shape_distance.cpp \
	$(KNOT_ENERGY_FLOW_HEADERS) | native-deps
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 \
		numerics/cli/knot-shape-distance.cpp \
		numerics/knot_energy_flow/closed_polygon.cpp \
		numerics/knot_energy_flow/geometry.cpp \
		numerics/knot_energy_flow/polygon_io.cpp \
		numerics/knot_energy_flow/shape_distance.cpp $(LDFLAGS) -o "$@"

$(NATIVE_BUILD_DIR)/knot-resample-polygon: \
	numerics/cli/knot-resample-polygon.cpp \
	numerics/knot_energy_flow/closed_polygon.cpp \
	numerics/knot_energy_flow/geometry.cpp \
	numerics/knot_energy_flow/polygon_io.cpp \
	$(KNOT_ENERGY_FLOW_HEADERS) | native-deps
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 \
		numerics/cli/knot-resample-polygon.cpp \
		numerics/knot_energy_flow/closed_polygon.cpp \
		numerics/knot_energy_flow/geometry.cpp \
		numerics/knot_energy_flow/polygon_io.cpp $(LDFLAGS) -o "$@"

$(NATIVE_BUILD_DIR)/knot-energy-check: numerics/checks/knot-energy-check.cpp $(KNOT_ENERGY_FLOW_LIBRARY_SOURCES) $(KNOT_ENERGY_FLOW_HEADERS) | native-deps
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 numerics/checks/knot-energy-check.cpp \
		$(KNOT_ENERGY_FLOW_LIBRARY_SOURCES) $(LDFLAGS) -o "$@"

$(NATIVE_BUILD_DIR)/geometry-check: \
	numerics/checks/geometry-check.cpp \
	numerics/knot_energy_flow/closed_polygon.cpp \
	numerics/knot_energy_flow/geometry.cpp \
	numerics/knot_energy_flow/topology_guard.cpp \
	$(KNOT_ENERGY_FLOW_HEADERS) | native-deps
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 \
		numerics/checks/geometry-check.cpp \
		numerics/knot_energy_flow/closed_polygon.cpp \
		numerics/knot_energy_flow/geometry.cpp \
		numerics/knot_energy_flow/topology_guard.cpp $(LDFLAGS) -o "$@"

$(NATIVE_BUILD_DIR)/knot-input-check: numerics/checks/knot-input-check.cpp $(KNOT_ENERGY_FLOW_LIBRARY_SOURCES) $(KNOT_ENERGY_FLOW_HEADERS) | native-deps
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 numerics/checks/knot-input-check.cpp \
		$(KNOT_ENERGY_FLOW_LIBRARY_SOURCES) $(LDFLAGS) -o "$@"

check-code:
	$(PYTHON) scripts/check-module-size.py
	$(PYTHON) scripts/check-markdown-math.py

check-native: numerics
	$(NATIVE_BUILD_DIR)/geometry-check
	$(NATIVE_BUILD_DIR)/knot-energy-check
	$(NATIVE_BUILD_DIR)/knot-input-check

check-analysis: check-code analysis-setup numerics
	$(MAKE) check-native
	sh scripts/analysis-env.sh .venv/bin/python scripts/check-analysis.py
	sh scripts/analysis-env.sh .venv/bin/python scripts/check-energy-variants.py

knot-deformation: analysis-setup numerics
	@test ! -e "$(DEFORMATION_OUTPUT)" || { echo "Choose a new DEFORMATION_OUTPUT directory."; exit 2; }
	sh scripts/analysis-env.sh .venv/bin/python analysis/run_knot_deformation.py \
		"$(DEFORMATION_OUTPUT)" --points "$(DEFORMATION_POINTS)" --frames "$(DEFORMATION_FRAMES)"

knot-energy-flow: analysis-setup numerics
	@test ! -e "$(ENERGY_FLOW_OUTPUT)" || { echo "Choose a new ENERGY_FLOW_OUTPUT directory."; exit 2; }
	sh scripts/analysis-env.sh .venv/bin/python analysis/run_knot_energy_flow.py \
		"$(ENERGY_FLOW_OUTPUT)" --points "$(ENERGY_FLOW_POINTS)" \
		--frames "$(ENERGY_FLOW_FRAMES)" --steps-per-frame "$(ENERGY_FLOW_STEPS)" \
		--energy "$(ENERGY_FLOW_MODEL)" --exponent "$(ENERGY_FLOW_EXPONENT)"

multistart: analysis-setup numerics
	@test ! -e "$(MULTISTART_OUTPUT)" || { echo "Choose a new MULTISTART_OUTPUT directory."; exit 2; }
	sh scripts/analysis-env.sh .venv/bin/python analysis/run_multistart_experiment.py \
		"$(MULTISTART_OUTPUT)" --points "$(MULTISTART_POINTS)" \
		--starts "$(MULTISTART_STARTS)" --frames "$(MULTISTART_FRAMES)" \
		--steps-per-frame "$(MULTISTART_STEPS)"
	sh scripts/analysis-env.sh .venv/bin/python analysis/generate_multistart_report.py \
		"$(MULTISTART_OUTPUT)"

numerical-study: analysis-setup numerics
	@test ! -e "$(NUMERICAL_STUDY_OUTPUT)" || { echo "Choose a new NUMERICAL_STUDY_OUTPUT directory."; exit 2; }
	sh scripts/analysis-env.sh .venv/bin/python analysis/run_numerical_study.py \
		"$(NUMERICAL_STUDY_OUTPUT)"

# Regenerate GitHub figures and video from the bundled examples.
repository-report: analysis-setup
	sh scripts/analysis-env.sh .venv/bin/python analysis/generate_repository_report.py

check-report: analysis-setup
	sh scripts/analysis-env.sh .venv/bin/python scripts/check-repository-report.py

# Compile the TikZ source and convert it to SVG for GitHub.
docs-figures:
	sh scripts/render-doc-figures.sh

# Serve only saved results and listen on loopback.
dashboard: dashboard-setup frontend-build
	PHK_DEFORMATION_DIR="$(DEFORMATION_DATA)" PHK_ENERGY_FLOW_DIR="$(ENERGY_FLOW_DATA)" \
		sh scripts/analysis-env.sh .venv/bin/uvicorn app:app --app-dir dashboard --host 127.0.0.1 --port "$(DASHBOARD_PORT)"

check-dashboard: check-code dashboard-setup frontend-check
	PHK_DEFORMATION_DIR="$(DEFORMATION_DATA)" PHK_ENERGY_FLOW_DIR="$(ENERGY_FLOW_DATA)" \
		sh scripts/analysis-env.sh .venv/bin/python scripts/check-dashboard.py

check-sanitizers: native-deps
	mkdir -p "$(NATIVE_BUILD_DIR)"
	$(CXX) $(CPPFLAGS) -O1 -g -Wall -Wextra -Wpedantic -std=c++20 \
		-fsanitize=address,undefined -fno-omit-frame-pointer \
		numerics/checks/knot-energy-check.cpp $(KNOT_ENERGY_FLOW_LIBRARY_SOURCES) \
		$(LDFLAGS) -fsanitize=address,undefined -o "$(NATIVE_BUILD_DIR)/knot-energy-check-sanitized"
	"$(NATIVE_BUILD_DIR)/knot-energy-check-sanitized"
	$(CXX) $(CPPFLAGS) -O1 -g -Wall -Wextra -Wpedantic -Werror -std=c++20 \
		-fsanitize=address,undefined -fno-omit-frame-pointer \
		numerics/checks/geometry-check.cpp \
		numerics/knot_energy_flow/closed_polygon.cpp numerics/knot_energy_flow/geometry.cpp \
		numerics/knot_energy_flow/topology_guard.cpp $(LDFLAGS) \
		-fsanitize=address,undefined -o "$(NATIVE_BUILD_DIR)/geometry-check-sanitized"
	"$(NATIVE_BUILD_DIR)/geometry-check-sanitized"
	$(CXX) $(CPPFLAGS) -O1 -g -Wall -Wextra -Wpedantic -Werror -std=c++20 \
		-fsanitize=address,undefined -fno-omit-frame-pointer \
		numerics/checks/knot-input-check.cpp $(KNOT_ENERGY_FLOW_LIBRARY_SOURCES) \
		$(LDFLAGS) -fsanitize=address,undefined \
		-o "$(NATIVE_BUILD_DIR)/knot-input-check-sanitized"
	"$(NATIVE_BUILD_DIR)/knot-input-check-sanitized"
	$(CXX) $(CPPFLAGS) -O1 -g -Wall -Wextra -Wpedantic -Werror -std=c++20 \
		-fsanitize=address,undefined -fno-omit-frame-pointer \
		$(KNOT_ENERGY_FLOW_SOURCES) $(LDFLAGS) -fsanitize=address,undefined \
		-o "$(NATIVE_BUILD_DIR)/knot-energy-flow-sanitized"
	"$(NATIVE_BUILD_DIR)/knot-energy-flow-sanitized" curve trefoil 16 \
		--frames 2 --steps-per-frame 1 --energy scholtes --exponent 2 >/dev/null

check-security: security-setup check-sanitizers
	.venv/bin/bandit -q -r analysis dashboard scripts --severity-level medium --confidence-level medium
	.venv/bin/python scripts/test_dependency_audit.py
	@audit_status=0; \
	report="$$(.venv/bin/pip-audit --local --strict \
		--format json --desc off --progress-spinner off)" || audit_status=$$?; \
	printf '%s\n' "$$report" | .venv/bin/python scripts/check_dependency_audit.py "$$audit_status"

clean:
	rm -rf .build

# Keep dependencies and web builds inside the repository.
.PHONY: frontend-setup frontend-build frontend-check
frontend-setup:
	npm --prefix frontend ci --ignore-scripts

frontend-build: frontend-setup
	npm --prefix frontend run build

frontend-check: frontend-setup
	npm --prefix frontend run test
	npm --prefix frontend run build
