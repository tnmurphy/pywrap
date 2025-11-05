.PHONY: clean

main: main.c
	gcc -o main main.c $$(python3-config --embed --cflags --ldflags)

main.c: makewrapper.py example/amodule.py example/main.py modloader.py
	python3 makewrapper.py example/amodule -o $@ -s example/main -e example_encoding.txt

clean:
	rm main.c 
