"""Exécute le notebook avec le Python du projet et conserve ses résultats."""
import sys
import asyncio
import os
if sys.platform == 'win32' and sys.version_info < (3, 16):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
from pathlib import Path
from tempfile import TemporaryDirectory
import nbformat
from nbclient import NotebookClient
from jupyter_client.kernelspec import KernelSpecManager

root = Path(__file__).resolve().parents[1]
path = root / 'notebooks' / (sys.argv[1] if len(sys.argv) > 1 else '01_nettoyage_pretraitement.ipynb')
nb = nbformat.read(path, as_version=4)
nbformat.validate(nb)
with TemporaryDirectory() as temp:
    spec_dir = Path(temp) / 'carburants-validation'
    spec_dir.mkdir()
    import json
    (spec_dir / 'kernel.json').write_text(json.dumps(dict(
        argv=[sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
        display_name='Carburants validation', language='python')), encoding='utf-8')
    manager = KernelSpecManager(kernel_dirs=[temp])
    client = NotebookClient(nb, timeout=900, startup_timeout=60, kernel_name='carburants-validation',
                            resources={'metadata': {'path': str(root)}})
    from jupyter_client.manager import AsyncKernelManager
    client.km = AsyncKernelManager(kernel_name='carburants-validation', kernel_spec_manager=manager)
    client.on_cell_start = lambda cell, cell_index: print(f'Cellule {cell_index}: {cell.cell_type}', flush=True)
    print('Démarrage du noyau local...', flush=True)
    env = dict(os.environ, IPYTHONDIR=str(Path(temp) / 'ipython'))
    client.execute(cleanup_kc=True, env=env)
nbformat.write(nb, path)
print('Toutes les cellules ont été exécutées sans erreur :', path)
for cell in nb.cells:
    for output in cell.get('outputs', []):
        if output.output_type == 'stream':
            print(output.text)
