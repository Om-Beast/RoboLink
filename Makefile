.PHONY: build test run dashboard bench sanitize format
build:
	cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
	cmake --build build -j2
dashboard:
	cd apps/dashboard && npm ci && npm run build
run:
	PYTHONPATH=build:. python3 -m uvicorn services.gateway.app:app --host 127.0.0.1 --port 8000 --ws-max-size 1024 --no-access-log
test:
	ctest --test-dir build --output-on-failure
	PYTHONPATH=build:. python3 -m pytest tests/integration -q
	cd apps/dashboard && npm test
bench:
	PYTHONPATH=build:. python3 benchmarks/scripts/run.py
sanitize:
	cmake -S . -B build-sanitize -DROBOLINK_PYTHON=OFF -DROBOLINK_SANITIZERS=ON -DCMAKE_BUILD_TYPE=Debug
	cmake --build build-sanitize -j2
	ctest --test-dir build-sanitize --output-on-failure
format:
	clang-format -i core/include/robolink/*.hpp core/src/*.cpp core/tests/*.cpp ros2_ws/src/robolink_controller/src/*.cpp
	ruff format services tests/integration benchmarks/scripts scripts ros2_ws/src
	cd apps/dashboard && npx prettier --write src
