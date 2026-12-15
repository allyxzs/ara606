.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara606 demo

grafico:
	./bin/ara606 grafico assets/grafico.svg

serve:
	./bin/ara606 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara606 grafico /tmp/grafico-606.svg
	diff assets/grafico.svg /tmp/grafico-606.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
