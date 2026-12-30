/* ONO.exe: o programa do ONO. Carrega o Python que o instalador preparou em python\ e roda o pacote ono dentro deste processo.
   Assim o Windows mostra "ONO", com o ícone dele, na barra de tarefas e no Gerenciador de Tarefas, e não "Python" nem "Edge".
   Montar: ./montar.sh (mingw-w64). */
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

#define MAX 2048
#define PYDLL L"python313.dll"   /* a versão que o instalar.sh põe no pacote */
static wchar_t pasta[MAX], casa[MAX], versao[64];

static int parar(const wchar_t *texto) {
    if (!GetEnvironmentVariableW(L"ONO_CONFERE", NULL, 0)) MessageBoxW(NULL, texto, L"ONO", MB_ICONWARNING);
    return 3;
}

/* pyvenv.cfg: "home = C:\...\Python313" e "version = 3.13.7" */
static int ler_cfg(void) {
    wchar_t arq[MAX]; char l[MAX * 3]; wchar_t w[MAX]; FILE *f;
    _snwprintf(arq, MAX, L"%ls\\python\\pyvenv.cfg", pasta);
    if (!(f = _wfopen(arq, L"rb"))) return 0;
    while (fgets(l, sizeof l, f)) {
        wchar_t *v, *fim;
        if (!MultiByteToWideChar(CP_UTF8, 0, l, -1, w, MAX) || !(v = wcschr(w, L'='))) continue;
        *v++ = 0; while (*v == L' ') v++;
        for (fim = v + wcslen(v); fim > v && wcschr(L" \r\n", fim[-1]);) *--fim = 0;
        if (!wcsncmp(w, L"home", 4)) wcsncpy(casa, v, MAX - 1);
        if (!wcsncmp(w, L"version", 7)) wcsncpy(versao, v, 63);   /* version ou version_info */
    }
    fclose(f);
    return casa[0] && versao[0];
}

int WINAPI wWinMain(HINSTANCE h, HINSTANCE a, PWSTR c, int m) {
    wchar_t dll[MAX], lanca[MAX], *b, **args; int maior = 0, menor = 0, i; HMODULE py;
    int (*rodar)(int, wchar_t **);
    (void)h; (void)a; (void)c; (void)m;
    GetModuleFileNameW(NULL, pasta, MAX);
    if ((b = wcsrchr(pasta, L'\\'))) *b = 0;
    SetCurrentDirectoryW(pasta);
    if (ler_cfg()) {   /* instalado pelo antigo INSTALAR ONO.bat: a pasta python aponta para o Python do computador */
        if (swscanf(versao, L"%d.%d", &maior, &menor) != 2) return parar(L"O ONO não está instalado por inteiro. Abra o instalador do ONO de novo.");
        _snwprintf(dll, MAX, L"%ls\\python%d%d.dll", casa, maior, menor);
        _snwprintf(lanca, MAX, L"%ls\\python\\Scripts\\pythonw.exe", pasta);
    } else {           /* Instalar-ONO.exe: o Python inteiro vem junto, só do ONO */
        _snwprintf(dll, MAX, L"%ls\\python\\" PYDLL, pasta);
        _snwprintf(lanca, MAX, L"%ls\\python\\pythonw.exe", pasta);
        _snwprintf(casa, MAX, L"%ls\\python", pasta);
        AddDllDirectory(casa);   /* as bibliotecas acham ali as peças do Visual C++ que vêm com o Python */
    }
    if (!(py = LoadLibraryExW(dll, NULL, LOAD_WITH_ALTERED_SEARCH_PATH)) || !(rodar = (void *)GetProcAddress(py, "Py_Main")))
        return parar(L"Não achei o Python que o ONO usa. Abra o instalador do ONO de novo.");
    /* diz ao Python qual é o executável dele e, por aí, de quem são as bibliotecas */
    SetEnvironmentVariableW(L"__PYVENV_LAUNCHER__", lanca);
    SetEnvironmentVariableW(L"ONO_PROGRAMA", L"1");
    SetEnvironmentVariableW(L"PYTHONNOUSERSITE", L"1");   /* nada de bibliotecas soltas no computador */
    SetEnvironmentVariableW(L"PYTHONHOME", NULL);
    SetEnvironmentVariableW(L"PYTHONPATH", NULL);
    if (!(args = calloc(__argc + 3, sizeof *args))) return 3;
    args[0] = __wargv[0]; args[1] = L"-m"; args[2] = L"ono";
    for (i = 1; i < __argc; i++) args[i + 2] = __wargv[i];
    return rodar(__argc + 2, args);
}
