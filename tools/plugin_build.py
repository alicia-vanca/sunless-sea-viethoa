"""Biên dịch plugin trên Windows từ các gói công khai, không dùng thư mục game."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "work/plugin-packages"
NUGET = "https://api.nuget.org/v3-flatcontainer/"
PACKAGES = {
    "roslyn": (NUGET + "microsoft.net.compilers.toolset/4.14.0/microsoft.net.compilers.toolset.4.14.0.nupkg",
               "941a9cf3ea618d88d01a3dd6b1a45a06bcf07716a9f81ce4031caa3edd24a845"),
    "bepinex": ("https://github.com/BepInEx/BepInEx/releases/download/v5.4.23.6/BepInEx_win_x64_5.4.23.6.zip",
                "6c57a714a892efb4e9e1fef63d608a3391f30ec984031c465404e4ee381a0755"),
    "unity": ("https://nuget.bepinex.dev/v3/package/unityengine.modules/6000.3.2/unityengine.modules.6000.3.2.nupkg",
              "41fc86b27f9714c2bab05a708a632d2686ebc944d994a07e6680b0fe035756f6"),
    "ui": (NUGET + "unity3d.unityengine.ui/2018.3.5.1/unity3d.unityengine.ui.2018.3.5.1.nupkg",
           "071387af171d9097a2bd2ab73dcda57f8437fd184f2e797cdd7563d0f7c450f9"),
}


def package(name):
    url, expected = PACKAGES[name]
    path = CACHE / f"{name}-{expected}.zip"
    if not path.exists() or sha256(path.read_bytes()).hexdigest() != expected:
        print(f"Tải {url}", flush=True)
        data = subprocess.check_output(["curl.exe", "-fsSL", "--retry", "3", "--max-time", "120", url])
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Sai SHA-256: {url}")
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ZipFile(path)


def compile_plugin(out):
    if os.name != "nt":
        raise ValueError("Cần Windows để biên dịch plugin.")
    framework = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319"
    with tempfile.TemporaryDirectory() as tmp:
        with package("roslyn") as archive:
            for name in archive.namelist():
                if name.startswith("tasks/net472/") and name.count("/") == 2:
                    archive.extract(name, tmp)
        compiler = Path(tmp) / "tasks/net472/csc.exe"
        refs = [framework / "netstandard.dll"]
        for key, prefix, modules in (
            ("bepinex", "BepInEx/core/", ["0Harmony", "BepInEx"]),
            ("unity", "lib/net45/", ["UnityEngine", "UnityEngine.CoreModule", "UnityEngine.TextRenderingModule",
                                      "UnityEngine.UIModule", "UnityEngine.AssetBundleModule"]),
            ("ui", "lib/", ["UnityEngine.UI"]),
        ):
            with package(key) as archive:
                refs.extend(archive.extract(prefix + module + ".dll", tmp) for module in modules)
        subprocess.run([compiler, "/nologo", "/noconfig", "/deterministic", "/target:library", "/optimize+",
                        "/codepage:65001", "/r:System.dll", "/r:System.Core.dll", f"/out:{out}",
                        *(f"/r:{p}" for p in refs), *sorted((ROOT / "tools/ui").glob("*.cs"))], check=True)
