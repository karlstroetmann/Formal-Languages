Formal-Languages
================

Lecture notes and examples for my class on formal languages and compilers.

The compiled lecture notes are available as [formal-languages.pdf](https://github.com/karlstroetmann/Formal-Languages/releases/download/lecture-notes/formal-languages.pdf).

Running the Notebooks
---------------------

The directory `Python` contains the Jupyter notebooks that accompany the lecture notes, one directory per
chapter.  To run them, you need:

1. Python 3.12 or newer.
2. The Python packages `jupyterlab`, `larkita`, `pytunia`, `graphviz`, and `matplotlib`:

       pip install jupyterlab larkita pytunia graphviz matplotlib

3. The program Graphviz, which the package `graphviz` calls to draw automata and trees.  It is installed with
   `brew install graphviz` on macOS, with `sudo apt install graphviz` on Debian and Ubuntu, or with the
   installer from [graphviz.org](https://graphviz.org/download/) on Windows.
4. For chapters 12 and 13, a Java Development Kit (e.g. OpenJDK 21), since the notebooks run `java`, `javac`,
   and `javap`.

Optionally, `pip install pytunium` installs the simulator Pytunium that chapter 12 describes.  Then clone the
repository and start JupyterLab in the directory `Python`:

    git clone https://github.com/karlstroetmann/Formal-Languages.git
    cd Formal-Languages/Python
    jupyter lab

License
-------

The text and the figures of the lecture notes (the directory `Lecture-Notes`) are licensed under the
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License](https://creativecommons.org/licenses/by-nc-sa/4.0/)
(CC BY-NC-SA 4.0).  The programs and the notebooks are licensed under the GNU General Public License,
version 2 (see [LICENSE](LICENSE)).
