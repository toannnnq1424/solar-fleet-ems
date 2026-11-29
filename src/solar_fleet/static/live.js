// Scoped invalidations over a cookie-authenticated, read-only WebSocket.
// Existing forms are never replaced automatically while someone is editing.
export function createLiveFeed({ changed, ready, status, authenticated }) {
  let socket,
    timer,
    stopped = true,
    delay = 1000,
    cursor = 0,
    generation = 0;
  const listening = enabled => {
    const action = enabled ? 'addEventListener' : 'removeEventListener';
    window[action]('online', wake);
    document[action]('visibilitychange', wake);
  };
  function retry(version) {
    if (stopped || version !== generation) return;
    clearTimeout(timer);
    timer = setTimeout(() => { if (version === generation) connect(); }, delay);
    delay = Math.min(delay * 2, 30000);
  }
  function wake() {
    if (stopped || document.hidden || socket) return;
    clearTimeout(timer);
    connect();
  }
  function connect() {
    if (stopped || socket || !authenticated()) return;
    clearTimeout(timer);
    const version = generation;
    const url = new URL("/api/stream", location.href);
    url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
    url.searchParams.set("cursor", cursor);
    status("CONNECTING");
    let currentSocket;
    try { currentSocket = new WebSocket(url); }
    catch { status('DISCONNECTED'); retry(version); return; }
    socket = currentSocket;
    const current = () => !stopped && version === generation && socket === currentSocket;
    currentSocket.onopen = () => {
      if (!current()) return;
      delay = 1000;
      status("CONNECTED");
    };
    currentSocket.onmessage = (event) => {
      if (!current()) return;
      let packet;
      try {
        packet = JSON.parse(event.data);
        if (!packet || typeof packet !== 'object' || Array.isArray(packet) ||
            !['ready','heartbeat','changes','reset'].includes(packet.type) ||
            (packet.type !== 'ready' && (!Number.isSafeInteger(packet.cursor) || packet.cursor < 0)) ||
            (packet.cursor !== undefined && (!Number.isSafeInteger(packet.cursor) || packet.cursor < 0)) ||
            (packet.type !== 'reset' && packet.cursor !== undefined && packet.cursor < cursor) ||
            (packet.type === 'changes' && (!Array.isArray(packet.changes) || packet.changes.length > 500 || packet.changes.some(change =>
              !change || typeof change.site_id !== 'string' || !change.site_id ||
              typeof change.topic !== 'string' || !change.topic)))) throw new Error('Invalid stream');
      } catch {
        currentSocket.close();
        return;
      }
      if (Number.isSafeInteger(packet.cursor)) cursor = packet.cursor;
      if (packet.type === 'ready') ready?.(packet);
      if (packet.type === "changes" || packet.type === "reset") changed(packet);
    };
    currentSocket.onclose = (event) => {
      if (!current()) return;
      socket = null;
      status(event.code === 1008 ? "REAUTHENTICATE" : "DISCONNECTED");
      if (event.code === 1008) { stopped = true; listening(false); return; }
      retry(version);
    };
    currentSocket.onerror = () => { if (current()) currentSocket.close(); };
  }
  return {
    start() {
      if (!stopped) return;
      stopped = false;
      ++generation;
      cursor = 0;
      listening(true);
      connect();
    },
    stop() {
      stopped = true;
      ++generation;
      clearTimeout(timer);
      listening(false);
      const previous = socket;
      socket = null;
      previous?.close();
    },
  };
}
