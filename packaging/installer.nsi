Unicode true
Name "Windows Canary ${BETA_VERSION}"
VIProductVersion "0.1.0.3"
VIAddVersionKey "ProductName" "Windows Canary"
VIAddVersionKey "ProductVersion" "${BETA_VERSION}"
VIAddVersionKey "FileVersion" "${BETA_VERSION}"
VIAddVersionKey "FileDescription" "Windows Canary beta installer"
VIAddVersionKey "LegalCopyright" "Copyright 2026 Lee Shand"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\Windows Canary"
RequestExecutionLevel user
SetCompressor zlib
Icon "canary.ico"
UninstallIcon "canary.ico"
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
!define AUMID "WiredDifferently.WindowsCanary"
!define PRODUCT "Software\Microsoft\Windows\CurrentVersion\Uninstall\WindowsCanary"
!macro CheckClosed
  IfFileExists "$INSTDIR\runtime\pythonw.exe" 0 done
  ClearErrors
  FileOpen $0 "$INSTDIR\runtime\pythonw.exe" a
  IfErrors running
  FileClose $0
  Goto done
running:
  MessageBox MB_OK "Quit Windows Canary from its tray menu, then try again." /SD IDOK
  SetErrorLevel 2
  Abort
done:
!macroend
Section
  !insertmacro CheckClosed
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "${PAYLOAD}/*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\Windows Canary.lnk" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\canary.py"' "$INSTDIR\canary.ico"
  WriteRegStr HKCU "Software\Classes\AppUserModelId\${AUMID}" "DisplayName" "Windows Canary"
  WriteRegStr HKCU "Software\Classes\AppUserModelId\${AUMID}" "IconUri" "$INSTDIR\notification-icon.png"
  WriteRegStr HKCU "${PRODUCT}" "DisplayName" "Windows Canary"
  WriteRegStr HKCU "${PRODUCT}" "DisplayVersion" "${BETA_VERSION}"
  WriteRegStr HKCU "${PRODUCT}" "Publisher" "Lee Shand"
  WriteRegStr HKCU "${PRODUCT}" "DisplayIcon" "$INSTDIR\canary.ico"
  WriteRegStr HKCU "${PRODUCT}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${PRODUCT}" "NoModify" 1
  WriteRegDWORD HKCU "${PRODUCT}" "NoRepair" 1
SectionEnd
Section "Uninstall"
  !insertmacro CheckClosed
  Delete "$SMPROGRAMS\Windows Canary.lnk"
  DeleteRegKey HKCU "${PRODUCT}"
  DeleteRegKey HKCU "Software\Classes\AppUserModelId\${AUMID}"
  !include "${REMOVE_LIST}"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
