"""Load the small Windows Composition adapter using the installed .NET runtime."""

import hashlib
import os
from pathlib import Path
import subprocess
import tempfile


def backdrop_parameters(layout, scale):
    """Only visible listening surfaces receive blur; hit-test gaps never do."""
    from glass_desktop import hit_surfaces

    if not isinstance(layout, dict) or layout.get('view') != 'listen':
        return 0.0, []
    try:
        amount = float(layout.get('frost', 0))
    except (TypeError, ValueError):
        amount = 0
    if not 0 <= amount <= 100:
        amount = 0
    rectangles = layout.get('frost_rects', [])
    if not isinstance(rectangles, list) or len(rectangles) > 40:
        rectangles = []
    surfaces = hit_surfaces(rectangles, scale)
    return amount, [value for rectangle in surfaces for value in rectangle]


def blur_mix(amount):
    """(layer strength 0-1, extra blur radius) for a 0-100 slider value.

    Windows hands over a desktop that is already fully blurred, so a radius alone
    would jump from sharp to frosted at 1% and barely change after that.
    """
    amount = max(0.0, min(100.0, amount))
    return min(1.0, amount / 50), max(0.0, amount - 50) * 0.8


def load_backdrop_type():
    """Compile our source once per revision; never download or execute remote code."""
    from app_paths import WORK

    source = Path(__file__).with_name('native') / 'DesktopBackdrop.cs'
    system = Path(os.environ.get('SystemRoot', r'C:\Windows'))
    framework = system / 'Microsoft.NET/Framework64/v4.0.30319'
    metadata = system / 'System32/WinMetadata'
    digest = hashlib.sha256(source.read_bytes()).hexdigest()[:20]
    cache = WORK / 'native'
    cache.mkdir(parents=True, exist_ok=True)
    assembly = cache / ('DesktopBackdrop-' + digest + '.dll')
    if not assembly.is_file():
        references = list(metadata.glob('*.winmd'))
        if not references:
            raise OSError('Windows Composition metadata is unavailable')
        references.append(framework / 'System.Runtime.WindowsRuntime.dll')
        for name in ('System.Runtime', 'System.Runtime.InteropServices', 'System.Numerics.Vectors', 'System.Numerics'):
            candidates = sorted((system / 'Microsoft.NET/assembly/GAC_MSIL' / name).glob('*/*.dll'))
            if not candidates:
                raise OSError('Missing .NET assembly: ' + name)
            references.append(candidates[-1])
        with tempfile.TemporaryDirectory(prefix='backdrop-', dir=cache) as temporary:
            output = Path(temporary) / assembly.name
            result = subprocess.run(
                [
                    str(framework / 'csc.exe'),
                    '/nologo',
                    '/target:library',
                    '/out:' + str(output),
                    *('/r:' + str(p) for p in references),
                    str(source),
                ],
                capture_output=True,
                timeout=45,
                creationflags=0x08000000,
            )
            if result.returncode or not output.is_file():
                raise OSError('Native backdrop compilation failed: ' + result.stdout.decode(errors='replace')[:2000])
            output.replace(assembly)
    import clr

    clr.AddReference(str(assembly))
    from EchoCue.Native import DesktopBackdrop

    return DesktopBackdrop
