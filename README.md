## pywrap ##

**Author: Timothy N Murphy <tnmurphy@gmail.com>**


## Summary ##
This is yet another tool for making a single executable from a python program.

The output is a C program with your python code embedded into it in a disguised form.

The net result is that it is less likely that an average user will find it easy to modify that code. This is of course a "fig-leaf" (i.e. easily removed) but it may prove to be enough to prevent the "average" user from modifying the code or reading what it does.

## Example ##
Run the following to generate a program 'main.c' and compile it to a program called 'main'
```
   make -f example.mk 
```
The executable can then be run. It will demonstrate the import of an embedded module "amodule" by running a function for it. 
```
$ ./main
EXECUTED amodule
amodule function was called
```


## How to use it: ##

```

usage: makewrapper.py [-h] [-o WRAPPER_PATH] [-s SCRIPT] [-e ENCODING]
                      [-t SRCTOP]
                      module_list [module_list ...]

Create a C program that starts a python interpreter with specific modules
embedded in it.

positional arguments:
  module_list           list of modules that will be embedded

options:
  -h, --help            show this help message and exit
  -o, --output WRAPPER_PATH
                        The c source file to write to.
  -s, --script SCRIPT   script that will be executed when output binary is
                        created
  -e, --encoding-file ENCODING
                        name of file with 1st line being the characters to
                        encode from and line 2 being the ones to encode them
                        to. Both lines must be equal.
  -t, --srctop SRCTOP  Directory containing the modules that will be
                        embedded. defaults to CWD
```

Essentially one needs a list of modules that are to be embedded and a startup script that will get the program going. 
