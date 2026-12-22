"""Tạo UnityFS chỉ chứa chín phông Việt và material/texture của chúng."""
from copy import copy
from hashlib import sha256
from pathlib import Path

import UnityPy
from UnityPy.enums import ArchiveFlags, ClassIDType
from UnityPy.files.BundleFile import BundleFile
from UnityPy.files.ObjectReader import ObjectReader
from UnityPy.helpers.Tpk import get_typetree_node
from UnityPy.helpers.TypeTreeNode import TypeTreeNode

from patch_fonts import BACKUP, RESOURCE, STOCK, face_name, runtime_face, set_font_ascent, verify_face

FONTS = Path(__file__).resolve().parents[1] / "build/fonts"


def pointer(path_id):
    return {"m_FileID": 0, "m_PathID": path_id}


def build_bundle(game):
    original = game / RESOURCE
    if sha256(original.read_bytes()).hexdigest() != STOCK:
        original = game / BACKUP
    data = original.read_bytes()
    if sha256(data).hexdigest() != STOCK:
        raise ValueError("Cần resources.assets gốc của Sunless Sea 3.0.0.31.")
    assets = UnityPy.load(data).file
    keep, fonts, faces = {}, {}, {}
    for obj in assets.objects.values():
        if obj.type != ClassIDType.Font:
            continue
        tree = obj.read_typetree()
        raw = bytes(tree["m_FontData"])
        if raw not in faces:
            face = (FONTS / face_name(raw)).read_bytes()
            face, ascent = runtime_face(face)
            verify_face(raw, face)
            faces[raw] = face, ascent
        tree["m_FontData"], ascent = faces[raw]
        set_font_ascent(tree, ascent)
        obj.save_typetree(tree)
        fonts[tree["m_Name"]] = obj.path_id
        keep[obj.path_id] = obj
        for field in ("m_DefaultMaterial", "m_Texture"):
            key = tree[field]["m_PathID"]
            keep[key] = assets.objects[key]
    if len(fonts) != 9 or len(faces) != 5 or len(keep) != 27:
        raise ValueError("Bộ phông khác phiên bản đã kiểm tra.")
    # Material chỉ tham chiếu shader tích hợp của Unity.
    for obj in keep.values():
        if obj.type == ClassIDType.Material:
            tree = obj.read_typetree()
            shader = tree["m_Shader"]
            external = assets.externals[shader["m_FileID"] - 1]
            if external.path != "Library/unity default resources":
                raise ValueError("Sai shader phông.")
            shader["m_FileID"] = 1
            obj.save_typetree(tree)
    assets.externals = [external]
    assets.script_types = []
    assets.ref_types = []
    assets.types = [t for t in assets.types if t.class_id in (21, 28, 128)]
    for obj in keep.values():
        obj.type_id = assets.types.index(obj.serialized_type)
    # resources.assets không có đối tượng AssetBundle. Tạo bảng tra tên cho LoadAllAssets.
    info = copy(assets.types[0])
    info.class_id = 142
    info.old_type_hash = bytes(16)
    root = ObjectReader(assets, assets.reader, 1, len(assets.types), info, 142,
                        ClassIDType.AssetBundle, 0, 0, None, None)
    assets.types.append(info)
    preload = [pointer(key) for key in sorted(keep)]
    entries = [("assets/vi/" + name.lower() + ".font",
                {"preloadIndex": 0, "preloadSize": len(preload), "asset": pointer(key)})
               for name, key in sorted(fonts.items())]
    root.save_typetree({
        "m_Name": "vi-fonts", "m_PreloadTable": preload, "m_Container": entries,
        "m_MainAsset": {"preloadIndex": 0, "preloadSize": 0, "asset": pointer(0)},
        "m_RuntimeCompatibility": 1, "m_AssetBundleName": "vi-fonts", "m_Dependencies": [],
        "m_IsStreamedSceneAssetBundle": False, "m_ExplicitDataLayout": 0, "m_PathFlags": 0,
        "m_SceneHashes": [],
    })
    keep[1] = root
    assets.objects = keep
    # Unity cần cây kiểu khi nạp AssetBundle dựng ngoài Editor. Sao chép cây để giữ cache UnityPy.
    assets._enable_type_tree = True
    for t in assets.types:
        nodes = get_typetree_node(t.class_id, assets.version).to_dict_list()
        for node in nodes:
            node.pop("m_Children", None)
        t.node = TypeTreeNode.from_list(nodes)
        for node in t.node.traverse():
            node.m_TypeFlags = int(node.m_Type == "Array")
            node.m_RefTypeHash = 0
        t.type_dependencies = ()
    assets.flags = 4
    bundle = BundleFile.__new__(BundleFile)
    bundle.signature = "UnityFS"
    bundle.version = 8
    bundle.version_player = "5.x.x"
    bundle.version_engine = assets.unity_version
    bundle.dataflags = ArchiveFlags(64)
    bundle._uses_block_alignment = True
    bundle.files = {"CAB-" + sha256(assets.save()).hexdigest()[:32]: assets}
    payload = bundle.save()
    check = UnityPy.load(payload)
    actual = {obj.read_typetree()["m_Name"] for obj in check.objects if obj.type == ClassIDType.Font}
    if actual != set(fonts) or len(check.container) != len(fonts):
        raise ValueError("Không đọc lại được chín phông trong AssetBundle.")
    return payload
