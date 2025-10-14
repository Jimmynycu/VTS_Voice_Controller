# -*- mode: python ; coding: utf-8 -*-

block_cipher = None


a = Analysis(['vts_main.py'],
             pathex=['.'],
             binaries=[],
             datas=[
                ('config/models.yaml', 'config'),
                ('config/translations.yaml', 'config'),
                ('models', 'models')
             ],
             hiddenimports=['pyvts', 'websockets', 'loguru', 'qasync', 'PyQt6', 'yaml', 'numpy', 'sounddevice', 'scipy'],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher,
             noarchive=False)
pyz = PYZ(a.pure, a.zipped_data,
             cipher=block_cipher)
exe = EXE(pyz,
          a.scripts,
          a.binaries,
          a.zipfiles,
          a.datas,
          [],
          name='VTS_Voice_Controller',
          debug=False,
          bootloader_ignore_signals=False,
          strip=False,
          upx=True,
          upx_exclude=[],
          runtime_tmpdir=None,
          console=False,
          icon='icon.ico') # Optional: Add an icon