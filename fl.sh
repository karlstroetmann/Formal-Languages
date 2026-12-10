conda create -n fl
conda activate fl
conda install -y -c conda-forge python=3.14 jupyterlab 
conda install -y -c conda-forge graphviz
conda install -y -c conda-forge python-graphviz
pip install basedpyright      # type checker based on Pyright, used by all notebooks
pip install jupyterlab-lsp    # shows the errors found by basedpyright in JupyterLab while typing
pip install 'larkita>=0.10'   # canonical LR(1) parser generator, used by the notebooks
pip install 'pytunia>=0.8'    # JVM assembler, command pytunia, .locals, used in chapters 12 and 13
pip install 'pytunium>=0.9'   # simulator for the assembler programs of chapters 12 and 13
pip install matplotlib        # plots, e.g. in Chapter-03/03-Exam-Evaluation.ipynb
pip install ./Simulators/NFA2DFA     # command NFA2DFA, simulator for Section 4.3; 
pip install ./Simulators/RegExp2NFA  # command RegExp2NFA, simulator for Section 4.4; 
pip install ./Simulators/DFA2RegExp  # command DFA2RegExp, simulator for Section 4.5; 
pip install ./Simulators/Arden       # command Arden, Section 4.5 with Arden's lemma;
pip install ./Simulators/MinimizeDFA # command MinimizeDFA, simulator for Section 4.7;
pip install ./Simulators/LR-Table    # command LRStates, simulator for Section 10.5; 


