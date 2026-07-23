.PHONY: all build specimen check clean

all: build specimen check

build:
	uv run python scripts/build.py

specimen: build
	uv run python scripts/render_specimen.py

check: build
	uv run python scripts/check.py

clean:
	rm -f dist/*.ttf dist/*.woff2 dist/SHA256SUMS specimen/*.png
