run: Sum.class
	java Sum

Sum.class: Sum.jas
	python3 -c "import pytunia; pytunia.assemble('Sum.jas')"

hello: Hello.class
	java Hello

Hello.class: Hello.jas
	python3 -c "import pytunia; pytunia.assemble('Hello.jas')"

symbolic: SumSymbolic.class
	java SumSymbolic

SumSymbolic.class: SumSymbolic.jas
	python3 -c "import pytunia; pytunia.assemble('SumSymbolic.jas')"
