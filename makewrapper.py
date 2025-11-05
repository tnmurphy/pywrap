#!/bin/env python

"""
Create a python executable with embedded modules and a script
"""

import base64
import marshal
import argparse

import sys
import os
from pathlib import Path
from types import CodeType


def load_code(module) -> CodeType:
    """Load a module that is already compiled. Return the code object"""
    with open(module + ".pyc", "rb") as vpfile:
        code = vpfile.read()
    return code


def blocks(_list, size):
    """Split iterable into blocks with 'size' elements.  Yields each block"""
    for n in range(0, len(_list), size):
        yield _list[n : n + size]


def load_source(module_name: str) -> CodeType:
    """Load a python file and compile it. Return the code object"""
    filename = module_name + ".py"
    with open(filename, "rb") as vpfile:
        source = vpfile.read()
        code = compile(source, filename, "exec")
    return code


class Encoder:
    """An abstract class. Implementations disguise code and variable names but this one does nothing."""

    def __init__(self):
        self.encode_to = ""
        self.encode_from = ""

    def encode_str(self, _str: str) -> str:
        return _str

    def encode_bytes(self, _bytes: bytes) -> bytes:
        return _bytes

    @staticmethod
    def escape_cstr(_str):
        return _str.replace("\\", "\\\\").replace('"', '\\"')

    def encode_cstr(self, _str):
        """
        Return disguised version of string _str, mapping each character that
        appears in encode_from to the corresponding one in encode_to.
        Escapes backslashes and quotes so that the result can be written
        out as a string in a C program.
        """
        return self.escape_cstr(self.encode_str(_str))


class TranslateEncoder(Encoder):
    """Given from an to strings that must be equal length,
    translate like the tr utility - each
    character in from translates to the character at the
    corresponding position in to"""

    def __init__(self, encode_from, encode_to):
        assert len(encode_from) == len(encode_to)
        self.encode_to = encode_to
        self.encode_from = encode_from
        self.codemap = str.maketrans(encode_from, encode_to)

    def encode_str(self, _str: str) -> str:
        """
        Returns _str in a trivially encoded form, each character in
        encode_from is mapped to the equivalent one in encode_to - like the
        unix tr utility.
        """
        return str.translate(_str, self.codemap)

    def encode_bytes(self, _bytes: bytes) -> bytes:
        """
        Returns _bytes in a trivially encoded form, each character in
        encode_from is mapped to the equivalent one in encode_to - like the
        unix tr utility.
        """
        return bytes.translate(_bytes, self.codemap_bytes)


def path_to_modulename(p: str):
    return p.replace("/", ".").replace("\\", ".").split(".")[-1]


class CWrapper(object):
    """
    C program that is generated with a set of embedded modules and and
    an embedded script. This program starts up a python interpreter and
    runs the script. The embedded modules mask any similarly named
    modules in the filesystem.
    """

    def __init__(self, output, encoder: Encoder, srctop: str):
        self.output = output
        self.encoder = encoder
        self.srctop = srctop

    pathvarmap = str.maketrans(
        "./\\abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "___abcfCghijklmnQopqrsuvwxyzABDtEFGHIJKLMOPRSTUNVWXYdZe",
    )

    @staticmethod
    def path_to_varname(path):
        """Return a valid C variable name derived from the path parameter."""
        return str.translate(path, CWrapper.pathvarmap).replace("__", "_")

    def dump_code(self, code: CodeType):
        """
        Write a code object to a stream in the form of C strings, base64
        encoded and disguised. Escape any quotes or backslashes in the
        output
        """
        module_b64 = base64.b64encode(marshal.dumps(code)).decode("utf-8")
        for code_line in blocks(module_b64, 80):
            encoded_line = self.encoder.encode_cstr(code_line)
            self.output.write(f'    "{encoded_line}" \n')

    def _generate_module_loader(self, module_name: str):
        """
        Outputs C source code to self.output. Creates a loader such that
        when 'module' is imported, python will use this embedded code
        and not look externally.  The C code will be base64 encoded and
        trivially disguised.
        """
        builtinmodule_code = load_source(module_name)
        varname = CWrapper.path_to_varname(module_name)
        self.output.write(f'    static char {varname}[]= \\\n    "')
        self.output.write(
            self.encoder.encode_cstr(
                'sys.meta_path.append(CodeFinder(marshal.loads(base64.b64decode("'
            )
        )
        self.output.write('"\n')
        self.dump_code(builtinmodule_code)
        module_path = module_name.replace("/", ".").replace("\\", ".").split(".")[-1]
        self.output.write('    "' + self.encoder.encode_cstr(f'")),"{module_path}"))'))
        self.output.write('";\n')
        return varname

    def _generate_script_run(self, script_name: str):
        """
        Generates code to load and run a script.
        """
        code = load_source(script_name)
        varname = CWrapper.path_to_varname(script_name)
        self.output.write('static char {}[]= \\\n    "'.format(varname))
        self.output.write(
            self.encoder.encode_cstr('eval(marshal.loads(base64.b64decode("')
        )
        self.output.write('"\n')
        self.dump_code(code)
        self.output.write('    "' + self.encoder.encode_cstr('")))'))
        self.output.write('";\n\n')
        return varname

    def encode_all(self, input_files, script_name):
        """
        Writes out a complete C program that embeds a python script and
        modules.  When the C program startsd up the script gets executed.
        Code is discuised as are variable names and functions related to the
        disguising mechanism.
        """
        output = self.output
        output.write(
            """
/*
   Python wrapper

   LICENSE: Public Domain
*/


#include <Python.h>
#include <stdlib.h>
#include <stdio.h>

#define decode_from xi
#define decode_to  lf
#define decode acc

"""
        )

        output.write(
            'static char decode_from[] = "{}";\n'.format(
                self.encoder.escape_cstr(self.encoder.encode_to)
            )
        )
        output.write(
            'static char fc[]="{}";\n'.format(
                self.encoder.encode_cstr("import marshal;import base64;import sys;")
            )
        )
        output.write(
            'static char decode_to[]   = "{}";\n'.format(
                self.encoder.escape_cstr(self.encoder.encode_from)
            )
        )

        # Work out how to find the pywrap directory.

        pyrun_vars = [
            self._generate_script_run(os.path.join(self.srctop, "modloader"))
        ]

        # embed modules first so that any script can use them
        for module in input_files:
            output.write("\n/* module: {} */\n".format(module))
            pyrun_vars.append(self._generate_module_loader(module))

        # embed a script
        output.write("\n/* script: {} */\n".format(script_name))
        if script_name is not None:
            pyrun_vars.append(self._generate_script_run(script_name))

        output.write(
            """

static char *decode(char *input)
{
    int i,j;

    for (i = 0; input[i] != '\\0'; i++) {
        for (j=0; decode_from[j] != '\\0'; j++) {
            if (decode_from[j] == input[i]) {
                input[i] = decode_to[j];
                break;
            }
        }
    }

    return input;
}

int main(int argc, char *argv[])
{
    int rv = 0;

    /* override PYTHONPATH and PYTHONHOME with
         PYWRAP_PYTHONPATH
       and
         PYWRAP_PYTHONHOME

       so that an existing python installation
       can't influence our python selection.
    */

    char *pywrap_pythonhome = NULL;
    char *pywrap_pythonpath = NULL;

    pywrap_pythonhome = getenv("PYWRAP_PYTHONHOME");
    pywrap_pythonpath = getenv("PYWRAP_PYTHONPATH");

    if (pywrap_pythonhome) {
        putenv(pywrap_pythonhome-11); /* len("PYTHONHOME=") is 11 */
    } else {
        #ifdef HAVE_UNIX
        unsetenv("PYTHONHOME");
        #else
        putenv("PYTHONHOME=");
        #endif
    }

    if (pywrap_pythonpath) {
        putenv(pywrap_pythonpath-11);
    } else {
        #ifdef HAVE_UNIX
        unsetenv("PYTHONPATH");
        #else
        putenv("PYTHONPATH=");
        #endif
    }


    {
    PyStatus status;

    PyConfig config;
    PyConfig_InitPythonConfig(&config);
    config.isolated = 1;

    /* Decode command line arguments.
       Implicitly preinitialize Python (in isolated mode). */
    status = PyConfig_SetBytesArgv(&config, argc, argv);
    if (PyStatus_Exception(status)) {
        goto exception;
    }

    status = Py_InitializeFromConfig(&config);
    if (PyStatus_Exception(status)) {
        goto exception;
    }
    PyConfig_Clear(&config);


    /* Prepare the interpreter to read all our embedded scripts and modules */
"""
        )

        output.write("    PyRun_SimpleString(decode(fc));\n")
        output.write("\n    /* modloader: */\n")

        # embed modules first so that any script can use them
        for runstr in pyrun_vars:
            output.write("\n    rv=PyRun_SimpleString(decode({}));".format(runstr))
            output.write(
                """
    if (rv != 0) {
        return rv;
    }
"""
            )

        output.write(
            """
    return rv;

    exception:
        PyConfig_Clear(&config);
        if (PyStatus_IsExit(status)) {
        return status.exitcode;
        }
        /* Display the error message and exit the process with
           non-zero exit code */
        Py_ExitStatusException(status);
    }
}
"""
        )

    @classmethod
    def to_file(cls, modules, script_name, filename: str, encoder: Encoder, srctop: str):
        with open(filename, "w+") as wrapper_c:
            wrapper = cls(wrapper_c, encoder, srctop)
            wrapper.encode_all(modules, script_name)

    @classmethod
    def to_stdout(cls, modules, script_name:str, encoder: Encoder, srctop: str):
        wrapper = cls(sys.stdout, encoder, srctop)
        wrapper.encode_all(modules, script_name)


def load_encoding(filename: str) -> tuple[str, str]:
    from_ = None
    to = None
    with open(filename, "r") as f:
        from_ = f.readline().rstrip("\n\r")
        to = f.readline().rstrip("\n\r")
        assert len(from_) == len(to)
    return from_, to


if __name__ == "__main__":
    arg_parser = argparse.ArgumentParser(
        description="""Create a C program that starts a python 
               interpreter with specific modules embedded in it."""
    )

    arg_parser.add_argument(
        "-o",
        "--output",
        type=str,
        default="-",
        dest="wrapper_path",
        help="The c source file to write to.",
    )
    arg_parser.add_argument(
        "-s",
        "--script",
        type=str,
        default=None,
        dest="script",
        help="script that will be executed when output binary is created ",
    )
    arg_parser.add_argument(
        "-e",
        "--encoding-file",
        type=str,
        default=None,
        dest="encoding",
        help="""name of file with 1st line being the characters to encode
 from and line 2 being the ones to encode them to. Both lines must be equal.""",
    )
    arg_parser.add_argument(
        "-t",
        "--srctop",
        type=str,
        default=os.getcwd(),
        dest="srctop",
        help="""Directory containing the modules that will be embedded. defaults to CWD"""
    )
    arg_parser.add_argument(
        "module_list",
        type=str,
        nargs="+",
        help="list of modules that will be embedded",
    )
    args = arg_parser.parse_args()


    if args.encoding:
        encoder = TranslateEncoder(*load_encoding(args.encoding))
    else:
        encoder = Encoder()
    if args.wrapper_path == "-":
        CWrapper.to_stdout(args.module_list, args.script, encoder, args.srctop)
    else:
        CWrapper.to_file(args.module_list, args.script, args.wrapper_path, encoder, args.srctop)
