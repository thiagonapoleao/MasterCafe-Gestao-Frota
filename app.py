<!DOCTYPE html>
<html lang="pt-BR">

<head>
  <meta charset="UTF-8">
  <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>Gestão de Frota - Condutor</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://unpkg.com/lucide@latest"></script>
  <script>
    window.__stPendingRequests = {};
    window.__stInitialDataLoaded = false;

    function sendStreamlitMessage(type, data) {
      window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: type }, data), "*");
    }

    function setStreamlitFrameHeight() {
      const h = Math.max(document.documentElement.scrollHeight, document.body.scrollHeight, 760);
      sendStreamlitMessage("streamlit:setFrameHeight", { height: h });
    }

    function chamarBackendStreamlit(endpoint, payload = {}) {
      return new Promise((resolve, reject) => {
        const requestId = "req_" + Date.now() + "_" + Math.random().toString(36).substring(2, 9);
        window.__stPendingRequests[requestId] = { resolve, reject };
        sendStreamlitMessage("streamlit:setComponentValue", {
          value: {
            request_id: requestId,
            endpoint: endpoint,
            payload: payload
          }
        });
      });
    }

    const _originalFetch = window.fetch.bind(window);
    window.fetch = async function(resource, options = {}) {
      const url = typeof resource === "string" ? resource : (resource && resource.url ? resource.url : "");
      if (url.startsWith("/api/action") || url.startsWith("/api/sync")) {
        const endpoint = url.startsWith("/api/sync") ? "/api/sync" : "/api/action";
        let payload = {};
        if (options && options.body) {
          if (options.body instanceof Blob) {
            const txt = await options.body.text();
            payload = txt ? JSON.parse(txt) : {};
          } else if (typeof options.body === "string") {
            payload = JSON.parse(options.body);
          } else {
            payload = options.body;
          }
        }
        const data = await chamarBackendStreamlit(endpoint, payload);
        const ok = data && data.status !== "error";
        return new Response(JSON.stringify(data), {
          status: ok ? 200 : 500,
          statusText: ok ? "OK" : "Error",
          headers: { "Content-Type": "application/json; charset=utf-8" }
        });
      }
      return _originalFetch(resource, options);
    };

    window.addEventListener("message", function(event) {
      if (!event.data) return;

      if (event.data.type === "mobile_frota_sync_reply" && event.data.request_id) {
        const reqId = event.data.request_id;
        if (window.__stPendingRequests[reqId]) {
          const resolver = window.__stPendingRequests[reqId];
          delete window.__stPendingRequests[reqId];
          resolver.resolve(event.data.data);
        }
        return;
      }

      if (event.data.type !== "streamlit:render") return;
      const args = event.data.args || {};

      if (args.api_response && args.api_response.request_id) {
        const reqId = args.api_response.request_id;
        if (window.__stPendingRequests[reqId]) {
          const resolver = window.__stPendingRequests[reqId];
          delete window.__stPendingRequests[reqId];
          resolver.resolve(args.api_response.data);
        }
      }

      if (!window.__stInitialDataLoaded && args.dados_b64) {
        window.__stInitialDataLoaded = true;
        if (typeof window.__inicializarMobileFrota === "function") {
          window.__inicializarMobileFrota(args);
        }
      }
      setTimeout(setStreamlitFrameHeight, 120);
    });

    window.addEventListener("load", function() {
      sendStreamlitMessage("streamlit:componentReady", { apiVersion: 1 });
      setStreamlitFrameHeight();
      if (typeof ResizeObserver !== "undefined") {
        const observer = new ResizeObserver(() => setStreamlitFrameHeight());
        observer.observe(document.body);
      }
    });
  </script>
  <style>
    :root {
      color-scheme: light;
    }
    body {
      font-family: 'Inter', system-ui, -apple-system, sans-serif;
      background-color: #f1f5f9;
      color: #0f172a;
      margin: 0;
      padding: 0;
      -webkit-tap-highlight-color: transparent;
    }
    input, select {
      background-color: #ffffff !important;
      color: #0f172a !important;
    }
  </style>
</head>

<body class="bg-slate-100 min-h-screen flex flex-col items-center justify-start px-3 py-4 sm:py-8">

  <div id="modalProcessando"
    class="hidden fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
    <div class="bg-white rounded-3xl p-6 max-w-xs w-full shadow-2xl border border-slate-200 flex flex-col items-center text-center space-y-3">
      <div class="w-12 h-12 rounded-2xl bg-sky-50 text-sky-600 flex items-center justify-center">
        <svg class="animate-spin h-6 w-6 text-sky-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
        </svg>
      </div>
      <h3 id="modalTitulo" class="text-sm font-extrabold text-slate-900">Processando...</h3>
      <p id="modalSub" class="text-xs text-slate-500">Sincronizando com o banco de dados.</p>
    </div>
  </div>

  <!-- TELA 1: LOGIN -->
  <div id="telaLogin" class="w-full max-w-md bg-white rounded-3xl border border-slate-200 shadow-xl p-6 sm:p-8 space-y-6 my-auto">
    <div class="text-center space-y-3">
      <div class="inline-flex items-center justify-center p-2 bg-white rounded-2xl border border-slate-200 shadow-sm mx-auto"
        style="height: 68px; min-width: 68px;">
        <img id="loginLogoImg" alt="Logotipo" class="max-h-13 w-auto object-contain"
          onload="this.classList.remove('hidden'); document.getElementById('loginLogoFallback').classList.add('hidden');"
          onerror="this.classList.add('hidden'); document.getElementById('loginLogoFallback').classList.remove('hidden');">
        <div id="loginLogoFallback"
          class="hidden w-12 h-12 bg-sky-600 text-white rounded-xl flex items-center justify-center font-black text-xl">
          🚗
        </div>
      </div>
      <div>
        <h1 class="text-xl font-black text-slate-900">Controle de Frotas</h1>
        <p class="text-xs text-slate-500 mt-0.5">Portal Mobile do Condutor</p>
      </div>
    </div>

    <form id="formLoginMobile" onsubmit="executarLoginMobile(event)" class="space-y-4">
      <div>
        <label class="block text-xs font-bold text-slate-700 mb-1.5">Usuário *</label>
        <input type="text" id="inputLoginUsuario" required autocomplete="username"
          placeholder="Digite seu usuário"
          oninput="this.value = this.value.toLowerCase()"
          class="w-full text-base rounded-2xl border border-slate-300 bg-white px-4 py-3 text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500 font-medium">
      </div>

      <div>
        <label class="block text-xs font-bold text-slate-700 mb-1.5">Senha *</label>
        <input type="password" id="inputLoginSenha" required autocomplete="current-password"
          placeholder="Digite sua senha"
          class="w-full text-base rounded-2xl border border-slate-300 bg-white px-4 py-3 text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500 font-medium">
      </div>

      <div id="boxErroLogin"
        class="hidden p-3 rounded-2xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold flex items-center gap-2">
        <i data-lucide="alert-circle" class="w-4 h-4 shrink-0"></i>
        <span id="msgErroLogin">Usuário ou senha incorretos.</span>
      </div>

      <button type="submit" id="btnEntrarMobile"
        class="w-full py-3.5 px-4 rounded-2xl bg-sky-600 hover:bg-sky-700 active:scale-[0.99] text-white font-bold text-sm shadow-lg shadow-sky-600/25 transition flex items-center justify-center gap-2 cursor-pointer">
        <i data-lucide="log-in" class="w-4 h-4"></i>
        Entrar no Sistema
      </button>
    </form>
  </div>

  <!-- TELA 2: APLICATIVO LOGADO -->
  <div id="telaAppLogado" class="hidden w-full max-w-md space-y-4 pb-8">

    <header class="bg-white rounded-2xl border border-slate-200 shadow-sm p-3.5 flex items-center justify-between gap-2">
      <div class="flex items-center gap-2.5 min-w-0">
        <div class="p-1 bg-white rounded-xl border border-slate-200 shrink-0 flex items-center justify-center"
          style="height: 44px; width: 44px;">
          <img id="headerLogoImg" alt="Logotipo" class="max-h-9 w-auto object-contain"
            onload="this.classList.remove('hidden'); document.getElementById('headerLogoFallback').classList.add('hidden');"
            onerror="this.classList.add('hidden'); document.getElementById('headerLogoFallback').classList.remove('hidden');">
          <div id="headerLogoFallback"
            class="hidden w-8 h-8 bg-sky-600 text-white rounded-lg flex items-center justify-center font-black text-sm">
            🚗
          </div>
        </div>
        <div class="min-w-0">
          <h2 id="headerNomeCondutor" class="text-sm font-extrabold text-slate-900 truncate">Condutor</h2>
          <p class="text-[11px] text-slate-500 truncate">Acesso: <span id="headerBaseCondutor" class="font-semibold text-sky-700">Geral</span></p>
        </div>
      </div>

      <div class="flex items-center gap-1.5 shrink-0">
        <button type="button" onclick="sincronizarAgora()" title="Atualizar dados"
          class="p-2 rounded-xl bg-emerald-50 text-emerald-700 border border-emerald-200 hover:bg-emerald-100 active:scale-95 transition cursor-pointer">
          <i data-lucide="refresh-cw" class="w-4 h-4"></i>
        </button>
        <button type="button" onclick="executarLogoutMobile()" title="Sair"
          class="px-2.5 py-2 rounded-xl bg-rose-50 text-rose-700 border border-rose-200 hover:bg-rose-100 active:scale-95 text-xs font-bold flex items-center gap-1 transition cursor-pointer">
          <i data-lucide="log-out" class="w-3.5 h-3.5"></i>
          Sair
        </button>
      </div>
    </header>

    <div id="boxFeedbackGlobal"
      class="hidden p-3.5 rounded-2xl border text-xs font-semibold flex items-start justify-between gap-2 shadow-sm">
      <div class="flex items-start gap-2">
        <i id="iconFeedbackGlobal" data-lucide="check-circle" class="w-4 h-4 shrink-0 mt-0.5"></i>
        <span id="msgFeedbackGlobal">Operação realizada!</span>
      </div>
      <button type="button" onclick="document.getElementById('boxFeedbackGlobal').classList.add('hidden')"
        class="text-slate-500 hover:text-slate-800 font-bold">✕</button>
    </div>

    <div id="secaoViagemEmAndamento" class="hidden space-y-4">
      <div class="p-3.5 rounded-2xl bg-amber-50 border border-amber-300 text-amber-900 flex items-start gap-2.5 shadow-sm">
        <i data-lucide="navigation" class="w-5 h-5 text-amber-600 shrink-0 mt-0.5 animate-pulse"></i>
        <div>
          <p class="text-xs font-extrabold">Viagem em Andamento</p>
          <p class="text-[11px] text-amber-800 mt-0.5">
            Finalize o retorno deste veículo para liberar a abertura de uma nova viagem.
          </p>
        </div>
      </div>

      <section class="bg-white rounded-3xl border-2 border-sky-200 shadow-md p-5 space-y-3">
        <div class="flex items-center justify-between pb-2.5 border-b border-slate-100">
          <span class="text-[11px] font-bold uppercase tracking-wider text-slate-400">Resumo da Rota Ativa</span>
          <span id="resumoRvCodigo"
            class="font-mono text-xs font-black px-2.5 py-1 rounded-lg bg-sky-600 text-white">
            RV-0000000-2026-0001
          </span>
        </div>

        <div class="grid grid-cols-2 gap-3 text-xs">
          <div class="col-span-2 bg-slate-50 p-3 rounded-xl border border-slate-200/80">
            <span class="text-[10px] font-bold text-slate-400 uppercase block">Veículo em Uso</span>
            <div class="flex items-center gap-2 mt-0.5">
              <span id="resumoPlaca" class="font-mono text-xs font-black px-2 py-0.5 rounded bg-slate-900 text-white">ABC1D23</span>
              <span id="resumoVeiculo" class="font-extrabold text-slate-900 text-sm">Veículo</span>
            </div>
          </div>

          <div class="bg-slate-50 p-2.5 rounded-xl border border-slate-200/80">
            <span class="text-[10px] font-bold text-slate-400 uppercase block">Data / Hora Saída</span>
            <span id="resumoSaida" class="font-bold text-slate-800 mt-0.5 block">00/00/0000 00:00</span>
          </div>

          <div class="bg-slate-50 p-2.5 rounded-xl border border-slate-200/80">
            <span class="text-[10px] font-bold text-slate-400 uppercase block">Km Inicial</span>
            <span id="resumoKmInicial" class="font-mono font-extrabold text-sky-700 text-sm mt-0.5 block">0 km</span>
          </div>

          <div class="col-span-2 bg-slate-50 p-2.5 rounded-xl border border-slate-200/80">
            <span class="text-[10px] font-bold text-slate-400 uppercase block">Destino Informado</span>
            <span id="resumoDestino" class="font-semibold text-slate-800 mt-0.5 block">-</span>
          </div>
        </div>
      </section>

      <section class="bg-white rounded-3xl border border-slate-200 shadow-md p-5 space-y-4">
        <div class="flex items-center gap-2.5 pb-2 border-b border-slate-100">
          <div class="p-2 rounded-xl bg-emerald-100 text-emerald-700">
            <i data-lucide="flag" class="w-4 h-4"></i>
          </div>
          <div>
            <h3 class="text-sm font-extrabold text-slate-900">Start Final (Encerrar Viagem)</h3>
            <p class="text-[11px] text-slate-500">Informe a data, hora e quilometragem de retorno</p>
          </div>
        </div>

        <form id="formStartFinal" onsubmit="executarStartFinal(event)" class="space-y-3.5">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-bold text-slate-700 mb-1">Data Final *</label>
              <input type="date" id="finalData" required onchange="atualizarPreviaEncerramento()"
                class="w-full text-sm rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-slate-900 font-semibold">
            </div>
            <div>
              <label class="block text-xs font-bold text-slate-700 mb-1">Hora Final *</label>
              <input type="time" id="finalHora" required onchange="atualizarPreviaEncerramento()"
                class="w-full text-sm rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-slate-900 font-semibold">
            </div>
          </div>

          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">Km Final *</label>
            <input type="number" step="1" min="0" inputmode="numeric" id="finalKm" required
              placeholder="Digite o KM atual do painel"
              oninput="atualizarPreviaEncerramento()"
              class="w-full text-base font-mono font-extrabold rounded-xl border border-slate-300 bg-white px-3.5 py-3 text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500">
          </div>

          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">Destino / Rota Realizada</label>
            <input type="text" id="finalDestino"
              class="w-full text-sm rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-slate-900">
          </div>

          <div class="grid grid-cols-2 gap-2.5 bg-emerald-50/70 p-3 rounded-2xl border border-emerald-200 text-xs">
            <div>
              <span class="text-[10px] font-bold text-emerald-800 uppercase block">KM Percorrido</span>
              <span id="previaKmPercorrido" class="font-mono font-black text-emerald-700 text-sm">0 km</span>
            </div>
            <div class="text-right">
              <span class="text-[10px] font-bold text-emerald-800 uppercase block">Tempo de Uso</span>
              <span id="previaTempoUso" class="font-mono font-black text-emerald-700 text-sm">00h 00min</span>
            </div>
          </div>

          <button type="submit" id="btnConcluirViagem"
            class="w-full py-3.5 px-4 rounded-2xl bg-emerald-600 hover:bg-emerald-700 active:scale-[0.99] text-white font-bold text-sm shadow-lg shadow-emerald-600/25 transition flex items-center justify-center gap-2 cursor-pointer">
            <i data-lucide="check-circle-2" class="w-4 h-4"></i>
            Concluir Viagem (Start Final)
          </button>
        </form>
      </section>
    </div>

    <div id="secaoNovaViagem" class="hidden space-y-4">
      <section class="bg-white rounded-3xl border border-slate-200 shadow-md p-5 space-y-3.5">
        <div class="flex items-center justify-between gap-2 pb-2 border-b border-slate-100">
          <div class="flex items-center gap-2.5">
            <div class="p-2 rounded-xl bg-sky-100 text-sky-700">
              <i data-lucide="car" class="w-4 h-4"></i>
            </div>
            <div>
              <h3 class="text-sm font-extrabold text-slate-900">1. Escolha o Veículo</h3>
              <p id="subtituloFiltroFrota" class="text-[11px] text-slate-500">Selecione a placa disponível</p>
            </div>
          </div>
          <span id="badgeQtdVeiculosDisponiveis"
            class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-sky-50 text-sky-700 border border-sky-200">
            0 veículos
          </span>
        </div>

        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1.5">Veículo (Placa - Descrição) *</label>
          <select id="selectVeiculoFrota" onchange="aoSelecionarVeiculoMobile()"
            class="w-full text-sm font-bold rounded-2xl border border-slate-300 bg-white px-3.5 py-3 text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500">
            <option value="">-- Selecione um veículo --</option>
          </select>
        </div>

        <div id="alertaVeiculoEmUso"
          class="hidden p-3.5 rounded-2xl bg-rose-50 border border-rose-300 text-rose-900 space-y-1">
          <div class="flex items-center gap-2 text-xs font-extrabold text-rose-700">
            <i data-lucide="ban" class="w-4 h-4 shrink-0"></i>
            <span>Veículo Indisponível (Viagem em Aberto)</span>
          </div>
          <p id="textoVeiculoEmUso" class="text-[11px] text-rose-800 leading-relaxed"></p>
        </div>

        <div id="cardPreviaVeiculo"
          class="hidden p-3.5 rounded-2xl bg-sky-50/70 border border-sky-200 space-y-2 text-xs">
          <div class="flex items-center justify-between">
            <span class="text-[10px] font-bold text-sky-800 uppercase">Registro de Viagem</span>
            <span id="previaCodigoRv" class="font-mono text-xs font-black px-2.5 py-0.5 rounded-lg bg-sky-600 text-white">
              RV-0000000-2026-0001
            </span>
          </div>
          <div class="grid grid-cols-2 gap-2 pt-1 border-t border-sky-200/60">
            <div>
              <span class="text-[10px] text-slate-500 block">Placa / Veículo</span>
              <span id="previaPlacaVeiculo" class="font-bold text-slate-900">-</span>
            </div>
            <div class="text-right">
              <span class="text-[10px] text-slate-500 block">Base / Pernoite</span>
              <span id="previaPernoiteVeiculo" class="font-semibold text-slate-700">-</span>
            </div>
          </div>
        </div>
      </section>

      <section id="cardFormStartInicial" class="hidden bg-white rounded-3xl border border-slate-200 shadow-md p-5 space-y-4">
        <div class="flex items-center gap-2.5 pb-2 border-b border-slate-100">
          <div class="p-2 rounded-xl bg-sky-600 text-white">
            <i data-lucide="play" class="w-4 h-4"></i>
          </div>
          <div>
            <h3 class="text-sm font-extrabold text-slate-900">2. Start Inicial (Saída)</h3>
            <p class="text-[11px] text-slate-500">Confira a data/hora atual e informe o Km e destino</p>
          </div>
        </div>

        <form id="formStartInicial" onsubmit="executarStartInicial(event)" class="space-y-3.5">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-bold text-slate-700 mb-1">Data Inicial *</label>
              <input type="date" id="iniData" required onchange="atualizarPreviaRvAoMudarData()"
                class="w-full text-sm rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-slate-900 font-semibold">
            </div>
            <div>
              <label class="block text-xs font-bold text-slate-700 mb-1">Hora Inicial *</label>
              <input type="time" id="iniHora" required
                class="w-full text-sm rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-slate-900 font-semibold">
            </div>
          </div>

          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">Km Inicial *</label>
            <input type="number" step="1" min="1" inputmode="numeric" id="iniKm" required
              placeholder="Digite o KM atual do painel"
              class="w-full text-base font-mono font-extrabold rounded-xl border border-slate-300 bg-white px-3.5 py-3 text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500">
          </div>

          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">Destino *</label>
            <input type="text" id="iniDestino" required
              placeholder="Ex: Cliente Araraquara, Rota Centro..."
              class="w-full text-sm rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500">
          </div>

          <button type="submit" id="btnIniciarViagem"
            class="w-full py-3.5 px-4 rounded-2xl bg-sky-600 hover:bg-sky-700 active:scale-[0.99] text-white font-bold text-sm shadow-lg shadow-sky-600/25 transition flex items-center justify-center gap-2 cursor-pointer">
            <i data-lucide="send" class="w-4 h-4"></i>
            Iniciar Viagem (Start Inicial)
          </button>
        </form>
      </section>
    </div>

  </div>

  <script>
    lucide.createIcons();

    const BACKEND_API_URL = "/api/action";
    const STORAGE_KEY_USER = "mobile_frota_usuario_sessao";

    let estadoApp = {
      usuarios: [],
      frota: [],
      viagens_abertas: [],
      ultimas_viagens: [],
      server_date: "",
      server_time: "",
      server_year: ""
    };

    let usuarioLogado = null;
    let viagemAtivaCondutor = null;

    function decodificarBase64Utf8(b64Str) {
      if (!b64Str) return {};
      const binString = atob(b64Str.trim());
      const bytes = new Uint8Array(binString.length);
      for (let i = 0; i < binString.length; i++) {
        bytes[i] = binString.charCodeAt(i);
      }
      return JSON.parse(new TextDecoder("utf-8").decode(bytes));
    }

    function normalizarTexto(txt) {
      return String(txt || "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/\s+/g, " ")
        .trim()
        .toLowerCase();
    }

    function limparPlaca(p) {
      return String(p || "").replace(/[^A-Za-z0-9]/g, "").toUpperCase();
    }

    function dataIsoParaPtBr(isoStr) {
      if (!isoStr) return "-";
      const s = String(isoStr).trim();
      if (/^\d{4}-\d{2}-\d{2}/.test(s)) {
        const [a, m, d] = s.substring(0, 10).split("-");
        return `${d}/${m}/${a}`;
      }
      return s;
    }

    function obterDataAtualLocal() {
      const d = new Date();
      const pad = (n) => String(n).padStart(2, "0");
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    }

    function obterHoraAtualLocal() {
      const d = new Date();
      const pad = (n) => String(n).padStart(2, "0");
      return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
    }

    function abrirLoading(titulo, sub) {
      document.getElementById("modalTitulo").innerText = titulo;
      document.getElementById("modalSub").innerText = sub;
      document.getElementById("modalProcessando").classList.remove("hidden");
    }

    function fecharLoading() {
      document.getElementById("modalProcessando").classList.add("hidden");
    }

    function exibirFeedback(msg, tipo = "sucesso") {
      const box = document.getElementById("boxFeedbackGlobal");
      const msgEl = document.getElementById("msgFeedbackGlobal");
      const iconEl = document.getElementById("iconFeedbackGlobal");
      if (!box || !msgEl) return;

      msgEl.innerText = msg;
      if (tipo === "erro") {
        box.className = "p-3.5 rounded-2xl border bg-rose-50 border-rose-200 text-rose-800 text-xs font-semibold flex items-start justify-between gap-2 shadow-sm";
        iconEl.setAttribute("data-lucide", "alert-circle");
      } else {
        box.className = "p-3.5 rounded-2xl border bg-emerald-50 border-emerald-200 text-emerald-900 text-xs font-semibold flex items-start justify-between gap-2 shadow-sm";
        iconEl.setAttribute("data-lucide", "check-circle");
      }
      box.classList.remove("hidden");
      lucide.createIcons();
      setTimeout(setStreamlitFrameHeight, 100);
    }

    function salvarSessaoLocal(userObj) {
      usuarioLogado = userObj;
      try {
        localStorage.setItem(STORAGE_KEY_USER, JSON.stringify(userObj));
      } catch (e) { }
    }

    function carregarSessaoLocal() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY_USER);
        if (raw) {
          const parsed = JSON.parse(raw);
          if (parsed && parsed.usuario) return parsed;
        }
      } catch (e) { }
      return null;
    }

    function limparSessaoLocal() {
      usuarioLogado = null;
      viagemAtivaCondutor = null;
      try {
        localStorage.removeItem(STORAGE_KEY_USER);
      } catch (e) { }
    }

    async function executarLoginMobile(e) {
      if (e) e.preventDefault();
      const u = document.getElementById("inputLoginUsuario").value.trim().toLowerCase();
      const p = document.getElementById("inputLoginSenha").value.trim();
      const boxErro = document.getElementById("boxErroLogin");
      const msgErro = document.getElementById("msgErroLogin");

      if (!u || !p) return;

      const userLocal = (estadoApp.usuarios || []).find(item => {
        const uBanco = String(item.usuario || "").trim().toLowerCase();
        const sBanco = String(item.senha || "").trim();
        return uBanco === u && sBanco === p;
      });

      if (userLocal) {
        boxErro.classList.add("hidden");
        salvarSessaoLocal({
          id: userLocal.id,
          nome: userLocal.nome,
          usuario: userLocal.usuario,
          acesso: userLocal.acesso || "Geral"
        });
        renderizarInterfaceLogada();
        sincronizarSilencioso();
        return;
      }

      abrirLoading("Autenticando...", "Validando acesso na tabela usuario_frota.");
      try {
        const resp = await fetch(BACKEND_API_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json; charset=utf-8" },
          body: new Blob([JSON.stringify({ acao: "login", usuario: u, senha: p })], { type: "application/json" })
        });
        const data = await resp.json();
        fecharLoading();

        if (!resp.ok || data.status !== "success" || !data.user) {
          msgErro.innerText = data.message || "Usuário ou senha incorretos na tabela usuario_frota!";
          boxErro.classList.remove("hidden");
          return;
        }

        boxErro.classList.add("hidden");
        atualizarEstadoComResposta(data);
        salvarSessaoLocal(data.user);
        renderizarInterfaceLogada();
      } catch (err) {
        fecharLoading();
        msgErro.innerText = "Falha de conexão: " + err.message;
        boxErro.classList.remove("hidden");
      }
    }

    function executarLogoutMobile() {
      limparSessaoLocal();
      document.getElementById("formLoginMobile").reset();
      document.getElementById("telaAppLogado").classList.add("hidden");
      document.getElementById("telaLogin").classList.remove("hidden");
      setTimeout(setStreamlitFrameHeight, 100);
    }

    function atualizarEstadoComResposta(data) {
      if (Array.isArray(data.usuarios)) estadoApp.usuarios = data.usuarios;
      if (Array.isArray(data.frota)) estadoApp.frota = data.frota;
      if (Array.isArray(data.viagens_abertas)) estadoApp.viagens_abertas = data.viagens_abertas;
      if (Array.isArray(data.ultimas_viagens)) estadoApp.ultimas_viagens = data.ultimas_viagens;
      if (data.server_date) estadoApp.server_date = data.server_date;
      if (data.server_time) estadoApp.server_time = data.server_time;
      if (data.server_year) estadoApp.server_year = data.server_year;

      if (usuarioLogado && Array.isArray(estadoApp.usuarios)) {
        const atualizado = estadoApp.usuarios.find(
          x => String(x.usuario || "").trim().toLowerCase() === String(usuarioLogado.usuario || "").trim().toLowerCase()
        );
        if (atualizado) {
          salvarSessaoLocal({
            id: atualizado.id,
            nome: atualizado.nome,
            usuario: atualizado.usuario,
            acesso: atualizado.acesso || "Geral"
          });
        }
      }
    }

    async function sincronizarSilencioso() {
      if (!usuarioLogado) return;
      try {
        const resp = await fetch(BACKEND_API_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json; charset=utf-8" },
          body: new Blob([JSON.stringify({ acao: "sync" })], { type: "application/json" })
        });
        const data = await resp.json();
        if (resp.ok && data.status === "success") {
          atualizarEstadoComResposta(data);
          renderizarInterfaceLogada();
        }
      } catch (e) { }
    }

    async function sincronizarAgora() {
      if (!usuarioLogado) return;
      abrirLoading("Sincronizando...", "Consultando status atual da frota.");
      try {
        await sincronizarSilencioso();
      } finally {
        fecharLoading();
      }
    }

    function encontrarViagemAbertaUsuario() {
      if (!usuarioLogado) return null;
      const nomeNorm = normalizarTexto(usuarioLogado.nome);
      const loginNorm = normalizarTexto(usuarioLogado.usuario);

      return (estadoApp.viagens_abertas || []).find(v => {
        const cNorm = normalizarTexto(v.condutor);
        if (!cNorm) return false;
        return cNorm === nomeNorm || (loginNorm && cNorm === loginNorm);
      }) || null;
    }

    function renderizarInterfaceLogada() {
      if (!usuarioLogado) {
        document.getElementById("telaLogin").classList.remove("hidden");
        document.getElementById("telaAppLogado").classList.add("hidden");
        return;
      }

      document.getElementById("telaLogin").classList.add("hidden");
      document.getElementById("telaAppLogado").classList.remove("hidden");
      document.getElementById("headerNomeCondutor").innerText = usuarioLogado.nome || usuarioLogado.usuario;
      document.getElementById("headerBaseCondutor").innerText = usuarioLogado.acesso || "Geral";

      viagemAtivaCondutor = encontrarViagemAbertaUsuario();

      const secEmAndamento = document.getElementById("secaoViagemEmAndamento");
      const secNovaViagem = document.getElementById("secaoNovaViagem");

      if (viagemAtivaCondutor) {
        secEmAndamento.classList.remove("hidden");
        secNovaViagem.classList.add("hidden");

        document.getElementById("resumoRvCodigo").innerText = viagemAtivaCondutor.registro_de_viagem || `#${viagemAtivaCondutor.id}`;
        document.getElementById("resumoPlaca").innerText = limparPlaca(viagemAtivaCondutor.placa);
        document.getElementById("resumoVeiculo").innerText = viagemAtivaCondutor.veiculo || "Veículo";
        document.getElementById("resumoSaida").innerText = `${dataIsoParaPtBr(viagemAtivaCondutor.data_inicial)} às ${String(viagemAtivaCondutor.hora_inicial || "").substring(0, 5)}`;
        document.getElementById("resumoKmInicial").innerText = `${Number(viagemAtivaCondutor.km_inicial || 0).toLocaleString("pt-BR")} km`;
        document.getElementById("resumoDestino").innerText = viagemAtivaCondutor.destino || "-";

        document.getElementById("finalData").value = estadoApp.server_date || obterDataAtualLocal();
        document.getElementById("finalHora").value = estadoApp.server_time || obterHoraAtualLocal();
        document.getElementById("finalKm").value = "";
        document.getElementById("finalDestino").value = viagemAtivaCondutor.destino || "";
        atualizarPreviaEncerramento();
      } else {
        secEmAndamento.classList.add("hidden");
        secNovaViagem.classList.remove("hidden");
        popularSelectVeiculosMobile();
      }

      lucide.createIcons();
      setTimeout(setStreamlitFrameHeight, 150);
    }

    function popularSelectVeiculosMobile() {
      const sel = document.getElementById("selectVeiculoFrota");
      const subEl = document.getElementById("subtituloFiltroFrota");
      const badgeEl = document.getElementById("badgeQtdVeiculosDisponiveis");
      if (!sel) return;

      const valorAnterior = sel.value;
      const acessoBruto = String(usuarioLogado?.acesso || "Geral").trim();
      const acessoNorm = normalizarTexto(acessoBruto);
      const acessoGeral = ["geral", "todas", "todos", "adm", "admin", ""].includes(acessoNorm);

      if (subEl) {
        subEl.innerText = acessoGeral
          ? "Acesso Geral: todos os veículos da frota"
          : `Base: ${acessoBruto} (somente veículos desta cidade)`;
      }

      const veiculosFiltrados = (estadoApp.frota || []).filter(v => {
        if (acessoGeral) return true;
        const pernoiteNorm = normalizarTexto(v.local_pernoite);
        return pernoiteNorm === acessoNorm || pernoiteNorm.includes(acessoNorm) || acessoNorm.includes(pernoiteNorm);
      });

      if (badgeEl) {
        badgeEl.innerText = `${veiculosFiltrados.length} veículo(s)`;
      }

      const mapaOcupados = new Map();
      (estadoApp.viagens_abertas || []).forEach(va => {
        const p = limparPlaca(va.placa);
        if (p) mapaOcupados.set(p, va);
      });

      if (veiculosFiltrados.length === 0) {
        sel.innerHTML = `<option value="">Nenhum veículo cadastrado para ${acessoBruto}</option>`;
        aoSelecionarVeiculoMobile();
        return;
      }

      sel.innerHTML = '<option value="">-- Selecione um veículo --</option>';
      veiculosFiltrados.forEach(v => {
        const placa = limparPlaca(v.placa);
        const desc = String(v.descricao || "").trim();
        const ocupada = mapaOcupados.get(placa);

        const opt = document.createElement("option");
        opt.value = placa;
        opt.textContent = ocupada
          ? `${placa} - ${desc} [EM USO: ${ocupada.condutor}]`
          : `${placa} - ${desc}`;
        sel.appendChild(opt);
      });

      if (valorAnterior && Array.from(sel.options).some(o => o.value === valorAnterior)) {
        sel.value = valorAnterior;
      }
      aoSelecionarVeiculoMobile();
    }

    function calcularPreviaProximoRv(placaLimpa, anoStr) {
      const prefixo = `RV-${placaLimpa}-${anoStr}-`;
      let maior = 0;

      const todas = [...(estadoApp.ultimas_viagens || []), ...(estadoApp.viagens_abertas || [])];
      todas.forEach(v => {
        const rv = String(v.registro_de_viagem || "").trim().toUpperCase();
        if (rv.startsWith(prefixo)) {
          const partes = rv.split("-");
          if (partes.length === 4 && /^\d+$/.test(partes[3])) {
            const num = parseInt(partes[3], 10);
            if (num > maior) maior = num;
          }
        }
      });

      return `${prefixo}${String(maior + 1).padStart(4, "0")}`;
    }

    function aoSelecionarVeiculoMobile() {
      const placaSel = limparPlaca(document.getElementById("selectVeiculoFrota")?.value);
      const alertaUso = document.getElementById("alertaVeiculoEmUso");
      const textoUso = document.getElementById("textoVeiculoEmUso");
      const cardPrevia = document.getElementById("cardPreviaVeiculo");
      const cardFormIni = document.getElementById("cardFormStartInicial");

      alertaUso.classList.add("hidden");
      cardPrevia.classList.add("hidden");
      cardFormIni.classList.add("hidden");

      if (!placaSel) {
        setTimeout(setStreamlitFrameHeight, 100);
        return;
      }

      const viagemOcupando = (estadoApp.viagens_abertas || []).find(va => limparPlaca(va.placa) === placaSel);
      if (viagemOcupando) {
        textoUso.innerHTML = `A placa <strong>${placaSel}</strong> está em viagem aberta (<strong>${viagemOcupando.registro_de_viagem}</strong>) iniciada por <strong>${viagemOcupando.condutor}</strong> em ${dataIsoParaPtBr(viagemOcupando.data_inicial)} às ${String(viagemOcupando.hora_inicial || "").substring(0, 5)}. Escolha outro veículo.`;
        alertaUso.classList.remove("hidden");
        lucide.createIcons();
        setTimeout(setStreamlitFrameHeight, 100);
        return;
      }

      const veiculoObj = (estadoApp.frota || []).find(f => limparPlaca(f.placa) === placaSel);
      const dtIniEl = document.getElementById("iniData");
      const hrIniEl = document.getElementById("iniHora");

      if (!dtIniEl.value) dtIniEl.value = estadoApp.server_date || obterDataAtualLocal();
      if (!hrIniEl.value) hrIniEl.value = estadoApp.server_time || obterHoraAtualLocal();

      const anoRef = (dtIniEl.value || estadoApp.server_year || String(new Date().getFullYear())).substring(0, 4);
      const rvPrevisto = calcularPreviaProximoRv(placaSel, anoRef);

      document.getElementById("previaCodigoRv").innerText = rvPrevisto;
      document.getElementById("previaPlacaVeiculo").innerText = `${placaSel} - ${veiculoObj?.descricao || ""}`;
      document.getElementById("previaPernoiteVeiculo").innerText = veiculoObj?.local_pernoite || "Geral";

      cardPrevia.classList.remove("hidden");
      cardFormIni.classList.remove("hidden");
      lucide.createIcons();
      setTimeout(setStreamlitFrameHeight, 120);
    }

    function atualizarPreviaRvAoMudarData() {
      const placaSel = limparPlaca(document.getElementById("selectVeiculoFrota")?.value);
      const dtIni = document.getElementById("iniData")?.value;
      if (placaSel && dtIni && dtIni.length >= 4) {
        document.getElementById("previaCodigoRv").innerText = calcularPreviaProximoRv(placaSel, dtIni.substring(0, 4));
      }
    }

    async function executarStartInicial(e) {
      if (e) e.preventDefault();
      if (!usuarioLogado) return;

      const placaSel = limparPlaca(document.getElementById("selectVeiculoFrota").value);
      if (!placaSel) {
        exibirFeedback("Selecione um veículo da frota.", "erro");
        return;
      }

      const veiculoObj = (estadoApp.frota || []).find(f => limparPlaca(f.placa) === placaSel);
      const data_inicial = document.getElementById("iniData").value;
      const hora_inicial = document.getElementById("iniHora").value;
      const km_inicial = parseFloat(document.getElementById("iniKm").value) || 0;
      const destino = document.getElementById("iniDestino").value.trim();

      if (km_inicial <= 0) {
        exibirFeedback("O Km Inicial deve ser maior que zero.", "erro");
        return;
      }
      if (!destino) {
        exibirFeedback("Informe o destino da viagem.", "erro");
        return;
      }

      const btn = document.getElementById("btnIniciarViagem");
      btn.disabled = true;
      abrirLoading("Iniciando Viagem...", "Gerando registro RV e gravando saída no banco.");

      try {
        const resp = await fetch(BACKEND_API_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json; charset=utf-8" },
          body: new Blob([JSON.stringify({
            acao: "iniciar_viagem",
            condutor: usuarioLogado.nome || usuarioLogado.usuario,
            placa: placaSel,
            veiculo: veiculoObj?.descricao || "",
            data_inicial,
            hora_inicial,
            km_inicial,
            destino
          })], { type: "application/json" })
        });
        const data = await resp.json();
        fecharLoading();

        if (!resp.ok || data.status !== "success") {
          exibirFeedback(data.message || "Não foi possível iniciar a viagem.", "erro");
          if (data.viagens_abertas) {
            atualizarEstadoComResposta(data);
            renderizarInterfaceLogada();
          }
          return;
        }

        document.getElementById("formStartInicial").reset();
        atualizarEstadoComResposta(data);
        renderizarInterfaceLogada();
        exibirFeedback(data.message || "Viagem iniciada com sucesso!", "sucesso");
      } catch (err) {
        fecharLoading();
        exibirFeedback("Erro ao registrar saída: " + err.message, "erro");
      } finally {
        btn.disabled = false;
      }
    }

    function atualizarPreviaEncerramento() {
      if (!viagemAtivaCondutor) return;
      const kmIni = Number(viagemAtivaCondutor.km_inicial || 0);
      const kmFim = parseFloat(document.getElementById("finalKm").value);

      if (!isNaN(kmFim) && kmFim >= kmIni) {
        document.getElementById("previaKmPercorrido").innerText = `${(kmFim - kmIni).toLocaleString("pt-BR")} km`;
      } else {
        document.getElementById("previaKmPercorrido").innerText = "0 km";
      }

      const dtIni = String(viagemAtivaCondutor.data_inicial || "").substring(0, 10);
      const hrIni = String(viagemAtivaCondutor.hora_inicial || "").substring(0, 5);
      const dtFim = document.getElementById("finalData").value;
      const hrFim = document.getElementById("finalHora").value;

      if (dtIni && hrIni && dtFim && hrFim) {
        const msIni = new Date(`${dtIni}T${hrIni}:00`).getTime();
        const msFim = new Date(`${dtFim}T${hrFim}:00`).getTime();
        if (!isNaN(msIni) && !isNaN(msFim) && msFim >= msIni) {
          const totalMin = Math.floor((msFim - msIni) / 60000);
          const h = Math.floor(totalMin / 60);
          const m = totalMin % 60;
          document.getElementById("previaTempoUso").innerText = `${String(h).padStart(2, "0")}h ${String(m).padStart(2, "0")}min`;
        } else {
          document.getElementById("previaTempoUso").innerText = "00h 00min";
        }
      }
    }

    async function executarStartFinal(e) {
      if (e) e.preventDefault();
      if (!usuarioLogado || !viagemAtivaCondutor) return;

      const kmIni = Number(viagemAtivaCondutor.km_inicial || 0);
      const data_final = document.getElementById("finalData").value;
      const hora_final = document.getElementById("finalHora").value;
      const km_final = parseFloat(document.getElementById("finalKm").value);
      const destino = document.getElementById("finalDestino").value.trim();

      if (isNaN(km_final) || km_final <= 0) {
        exibirFeedback("Informe o Km Final do veículo.", "erro");
        return;
      }
      if (km_final < kmIni) {
        exibirFeedback(`O Km Final (${km_final}) não pode ser menor que o Km Inicial (${kmIni}).`, "erro");
        return;
      }

      const btn = document.getElementById("btnConcluirViagem");
      btn.disabled = true;
      abrirLoading("Concluindo Viagem...", "Calculando quilometragem, tempo de uso e encerrando rota.");

      try {
        const resp = await fetch(BACKEND_API_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json; charset=utf-8" },
          body: new Blob([JSON.stringify({
            acao: "finalizar_viagem",
            id: viagemAtivaCondutor.id,
            registro_de_viagem: viagemAtivaCondutor.registro_de_viagem,
            data_final,
            hora_final,
            km_final,
            destino
          })], { type: "application/json" })
        });
        const data = await resp.json();
        fecharLoading();

        if (!resp.ok || data.status !== "success") {
          exibirFeedback(data.message || "Falha ao concluir viagem.", "erro");
          return;
        }

        atualizarEstadoComResposta(data);
        renderizarInterfaceLogada();
        exibirFeedback(data.message || "Viagem concluída com sucesso!", "sucesso");
      } catch (err) {
        fecharLoading();
        exibirFeedback("Erro ao encerrar viagem: " + err.message, "erro");
      } finally {
        btn.disabled = false;
      }
    }

    window.__inicializarMobileFrota = function(args) {
      try {
        if (args.logo_base64_src) {
          const l1 = document.getElementById("loginLogoImg");
          const l2 = document.getElementById("headerLogoImg");
          if (l1) { l1.src = args.logo_base64_src; l1.classList.remove("hidden"); }
          if (l2) { l2.src = args.logo_base64_src; l2.classList.remove("hidden"); }
        }

        const dados = args.dados_b64 ? decodificarBase64Utf8(args.dados_b64) : {};
        atualizarEstadoComResposta(dados);

        const sessaoSalva = carregarSessaoLocal();
        if (sessaoSalva) {
          usuarioLogado = sessaoSalva;
          atualizarEstadoComResposta(dados);
          renderizarInterfaceLogada();
          sincronizarSilencioso();
        } else {
          document.getElementById("telaLogin").classList.remove("hidden");
          document.getElementById("telaAppLogado").classList.add("hidden");
        }
        setTimeout(setStreamlitFrameHeight, 150);
      } catch (err) {
        console.error("Erro ao inicializar app mobile frota:", err);
      }
    };
  </script>
</body>

</html>