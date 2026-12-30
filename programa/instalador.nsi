; Instalador do ONO: um arquivo só, com o Python e as bibliotecas dentro.
; Montar com ./instalar.sh, que passa VERSAO, FONTE (a pasta pronta), SAIDA, ICONE e LATERAL.
; /PROVA: instala sem atalhos e sem registro no Windows. Só para teste, junto com /S e /D=pasta.
Unicode true
ManifestDPIAware true
RequestExecutionLevel user
SetCompressor /SOLID lzma
!include MUI2.nsh
!include FileFunc.nsh
!include LogicLib.nsh
!include x64.nsh

Name "ONO"
OutFile "${SAIDA}"
InstallDir "$LOCALAPPDATA\Programs\ONO"
BrandingText "ONO ${VERSAO}  ·  JG Dias Advogados"
ShowInstDetails show
VIProductVersion "${VERSAO}.0"
VIAddVersionKey "ProductName" "ONO"
VIAddVersionKey "FileDescription" "Instalador do ONO"
VIAddVersionKey "CompanyName" "JG Dias Advogados"
VIAddVersionKey "LegalCopyright" "JG Dias Advogados"
VIAddVersionKey "FileVersion" "${VERSAO}"
VIAddVersionKey "ProductVersion" "${VERSAO}"

!define REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\ONO"
!define MUI_ICON "${ICONE}"
!define MUI_UNICON "${ICONE}"
!define MUI_WELCOMEFINISHPAGE_BITMAP "${LATERAL}"
!define MUI_WELCOMEFINISHPAGE_BITMAP_STRETCH AspectFitHeight
!define MUI_WELCOMEPAGE_TITLE "Instalar o ONO ${VERSAO}"
!define MUI_WELCOMEPAGE_TEXT "O ONO consulta os processos nos tribunais e responde com o Claude.$\r$\n$\r$\nSe o ONO estiver aberto, abra Configurações nele e clique em Encerrar o ONO.$\r$\n$\r$\nDeixe a internet ligada: na primeira vez, o instalador baixa o navegador do ONO, cerca de 320 MB.$\r$\n$\r$\nSeus dados e suas senhas não são apagados."
!define MUI_FINISHPAGE_TITLE "O ONO está pronto"
!define MUI_FINISHPAGE_TEXT "O atalho ficou na área de trabalho e no Menu Iniciar."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Abrir o ONO agora"
!define MUI_FINISHPAGE_RUN_FUNCTION Abrir
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "PortugueseBR"

Var Prova
Var Alvo
Var Args

; Arquivo que o Windows não deixa abrir para escrita está em uso.
!macro Olhar ARQ
  ${If} ${FileExists} "${ARQ}"
    ClearErrors
    FileOpen $1 "${ARQ}" a
    ${If} ${Errors}
      StrCpy $2 1
    ${Else}
      FileClose $1
    ${EndIf}
  ${EndIf}
!macroend
!macro Fechado UN
Function ${UN}Fechado
  denovo:
  StrCpy $2 0
  !insertmacro Olhar "$INSTDIR\ONO.exe"
  !insertmacro Olhar "$INSTDIR\python\python.exe"
  !insertmacro Olhar "$INSTDIR\python\pythonw.exe"
  !insertmacro Olhar "$INSTDIR\python\Scripts\python.exe"
  !insertmacro Olhar "$INSTDIR\python\Scripts\pythonw.exe"
  ${If} $2 = 1
    MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "O ONO está aberto.$\r$\n$\r$\nNele, abra Configurações, clique em Encerrar o ONO, espere ele fechar e clique em Repetir." /SD IDCANCEL IDRETRY denovo
    SetErrorLevel 5
    Abort "O ONO estava aberto. Nada foi mudado."
  ${EndIf}
FunctionEnd
!macroend
!insertmacro Fechado ""
!insertmacro Fechado "un."

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "O ONO precisa do Windows de 64 bits." /SD IDOK
    Abort
  ${EndIf}
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/PROVA" $1
  ${If} ${Errors}
    StrCpy $Prova 0
  ${Else}
    StrCpy $Prova 1
  ${EndIf}
FunctionEnd

Function Abrir
  SetOutPath "$INSTDIR"
  Exec '"$Alvo" $Args'
FunctionEnd

Section "ONO"
  Call Fechado
  DetailPrint "Trocando o programa..."
  ; só o programa sai; o navegador já baixado fica, e os dados estão em outra pasta
  SetDetailsPrint none
  Delete "$INSTDIR\ONO.exe.ok"
  RMDir /r "$INSTDIR\ono"
  RMDir /r "$INSTDIR\python"
  SetDetailsPrint both
  ${If} ${FileExists} "$INSTDIR\python\*.*"
    SetErrorLevel 6
    Abort "Não consegui trocar a versão antiga: há um arquivo em uso. Reinicie o computador e abra o instalador de novo."
  ${EndIf}
  DetailPrint "Copiando o ONO..."
  SetDetailsPrint textonly
  SetOutPath "$INSTDIR"
  File /r "${FONTE}/*"
  SetDetailsPrint both

  SetOutPath "$INSTDIR"
  DetailPrint "Conferindo o programa neste computador..."
  System::Call 'kernel32::SetEnvironmentVariable(t "ONO_CONFERE", t "1")'
  ClearErrors
  ExecWait '"$INSTDIR\ONO.exe" --confere' $0
  ${If} ${Errors}
    StrCpy $0 99
  ${EndIf}
  System::Call 'kernel32::SetEnvironmentVariable(t "ONO_CONFERE", p 0)'
  ${If} $0 = 0
    FileOpen $1 "$INSTDIR\ONO.exe.ok" w
    FileWrite $1 "ok"
    FileClose $1
    StrCpy $Alvo "$INSTDIR\ONO.exe"
    StrCpy $Args ""
  ${Else}
    DetailPrint "O ONO.exe não abriu neste computador (código $0). O atalho vai usar o Python do ONO."
    StrCpy $Alvo "$INSTDIR\python\pythonw.exe"
    StrCpy $Args "-m ono"
  ${EndIf}

  nsExec::ExecToLog '"$INSTDIR\python\python.exe" -u -m ono.baixar_navegador'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONINFORMATION "O ONO foi instalado, mas o navegador dele não foi baixado.$\r$\n$\r$\nPor enquanto ele usa o Edge ou o Chrome deste computador nas consultas. Para completar, abra este instalador de novo com a internet ligada." /SD IDOK
  ${EndIf}

  WriteUninstaller "$INSTDIR\Desinstalar.exe"
  ${If} $Prova = 0
    CreateShortcut "$DESKTOP\ONO.lnk" "$Alvo" "$Args" "$INSTDIR\ONO.exe" 0
    CreateShortcut "$SMPROGRAMS\ONO.lnk" "$Alvo" "$Args" "$INSTDIR\ONO.exe" 0
    WriteRegStr HKCU "${REG}" "DisplayName" "ONO"
    WriteRegStr HKCU "${REG}" "DisplayVersion" "${VERSAO}"
    WriteRegStr HKCU "${REG}" "Publisher" "JG Dias Advogados"
    WriteRegStr HKCU "${REG}" "DisplayIcon" "$INSTDIR\ONO.exe"
    WriteRegStr HKCU "${REG}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${REG}" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
    WriteRegStr HKCU "${REG}" "QuietUninstallString" '"$INSTDIR\Desinstalar.exe" /S'
    WriteRegDWORD HKCU "${REG}" "NoModify" 1
    WriteRegDWORD HKCU "${REG}" "NoRepair" 1
    ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
    WriteRegDWORD HKCU "${REG}" "EstimatedSize" $0
  ${EndIf}
  DetailPrint "Pronto."
SectionEnd

Section "Uninstall"
  Call un.Fechado
  ; um a um: se houver outra coisa na pasta, ela fica
  RMDir /r "$INSTDIR\ono"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\navegador"
  Delete "$INSTDIR\ONO.exe"
  Delete "$INSTDIR\ONO.exe.ok"
  Delete "$INSTDIR\LEIA-ME.txt"
  Delete "$INSTDIR\Desinstalar.exe"
  RMDir "$INSTDIR"
  ReadRegStr $0 HKCU "${REG}" "InstallLocation"
  ${If} $0 == "$INSTDIR"   ; uma cópia de prova não leva os atalhos do programa de verdade
    Delete "$DESKTOP\ONO.lnk"
    Delete "$SMPROGRAMS\ONO.lnk"
    DeleteRegKey HKCU "${REG}"
  ${EndIf}
  DetailPrint "Os dados e as senhas do ONO continuam neste computador."
SectionEnd
