/**
 * Zero-dependency loopback HTTP proxy bridge for authenticated HTTP / HTTPS / SOCKS5 upstreams.
 * Keeps proxy credentials completely off Chromium's command line.
 */

import http from "node:http";
import net from "node:net";
import tls from "node:tls";

function basicAuthHeader(username, password) {
  const token = Buffer.from(`${username || ""}:${password || ""}`, "utf8").toString("base64");
  return `Basic ${token}`;
}

function readExact(socket, length, timeoutMs = 20000) {
  return new Promise((resolve, reject) => {
    let chunks = [];
    let total = 0;
    const timer = setTimeout(() => {
      cleanup();
      reject(new Error("SOCKS5 handshake timeout"));
    }, timeoutMs);

    function cleanup() {
      clearTimeout(timer);
      socket.off("data", onData);
      socket.off("error", onError);
      socket.off("close", onClose);
    }

    function onData(chunk) {
      chunks.push(chunk);
      total += chunk.length;
      if (total >= length) {
        cleanup();
        const combined = Buffer.concat(chunks, total);
        const exact = combined.subarray(0, length);
        const rest = combined.subarray(length);
        if (rest.length > 0) {
          socket.unshift(rest);
        }
        resolve(exact);
      }
    }

    function onError(err) {
      cleanup();
      reject(err);
    }

    function onClose() {
      cleanup();
      reject(new Error("SOCKS5 upstream closed during handshake"));
    }

    socket.on("data", onData);
    socket.on("error", onError);
    socket.on("close", onClose);
  });
}

async function openSocks5Tunnel(upstream, targetHost, targetPort) {
  const sock = await new Promise((resolve, reject) => {
    const s = net.createConnection({ host: upstream.host, port: upstream.port });
    s.setNoDelay(true);
    const onErr = (err) => reject(err);
    s.once("error", onErr);
    s.once("connect", () => {
      s.off("error", onErr);
      resolve(s);
    });
  });

  try {
    const hasAuth = Boolean(upstream.username || upstream.password);
    sock.write(hasAuth ? Buffer.from([0x05, 0x02, 0x00, 0x02]) : Buffer.from([0x05, 0x01, 0x00]));
    const greet = await readExact(sock, 2);
    if (greet[0] !== 0x05 || greet[1] === 0xff) {
      throw new Error("SOCKS5 proxy rejected authentication methods");
    }
    if (greet[1] === 0x02) {
      const u = Buffer.from(upstream.username || "", "utf8");
      const p = Buffer.from(upstream.password || "", "utf8");
      if (u.length > 255 || p.length > 255) {
        throw new Error("SOCKS5 credentials exceed 255 bytes");
      }
      sock.write(Buffer.concat([Buffer.from([0x01, u.length]), u, Buffer.from([p.length]), p]));
      const authRes = await readExact(sock, 2);
      if (authRes[1] !== 0x00) {
        throw new Error("SOCKS5 username/password authentication failed");
      }
    }

    const hostBuf = Buffer.from(targetHost, "utf8");
    if (hostBuf.length > 255) {
      throw new Error("Target hostname exceeds 255 bytes");
    }
    const portBuf = Buffer.alloc(2);
    portBuf.writeUInt16BE(targetPort, 0);
    sock.write(Buffer.concat([Buffer.from([0x05, 0x01, 0x00, 0x03, hostBuf.length]), hostBuf, portBuf]));

    const head = await readExact(sock, 4);
    if (head[0] !== 0x05 || head[1] !== 0x00) {
      throw new Error(`SOCKS5 CONNECT rejected (reply=0x${head[1].toString(16)})`);
    }
    const atyp = head[3];
    if (atyp === 0x01) {
      await readExact(sock, 6);
    } else if (atyp === 0x04) {
      await readExact(sock, 18);
    } else if (atyp === 0x03) {
      const lenBuf = await readExact(sock, 1);
      await readExact(sock, lenBuf[0] + 2);
    } else {
      throw new Error(`Unsupported SOCKS5 ATYP: ${atyp}`);
    }
    return sock;
  } catch (err) {
    sock.destroy();
    throw err;
  }
}

async function openHttpUpstreamTunnel(upstream, targetHost, targetPort) {
  const isTls = upstream.protocol === "https";
  const sock = await new Promise((resolve, reject) => {
    const s = isTls
      ? tls.connect({ host: upstream.host, port: upstream.port, servername: upstream.host })
      : net.createConnection({ host: upstream.host, port: upstream.port });
    s.setNoDelay(true);
    const onErr = (err) => reject(err);
    s.once("error", onErr);
    s.once(isTls ? "secureConnect" : "connect", () => {
      s.off("error", onErr);
      resolve(s);
    });
  });

  try {
    const hostPort = targetHost.includes(":") ? `[${targetHost}]:${targetPort}` : `${targetHost}:${targetPort}`;
    const lines = [
      `CONNECT ${hostPort} HTTP/1.1`,
      `Host: ${hostPort}`,
      "Proxy-Connection: keep-alive",
    ];
    if (upstream.username || upstream.password) {
      lines.push(`Proxy-Authorization: ${basicAuthHeader(upstream.username, upstream.password)}`);
    }
    lines.push("", "");
    sock.write(lines.join("\r\n"));

    // Read HTTP response header
    let buf = Buffer.alloc(0);
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        cleanup();
        reject(new Error("Upstream proxy CONNECT timeout"));
      }, 20000);
      function cleanup() {
        clearTimeout(timer);
        sock.off("data", onData);
        sock.off("error", onErr);
        sock.off("close", onClose);
      }
      function onData(chunk) {
        buf = Buffer.concat([buf, chunk]);
        const idx = buf.indexOf("\r\n\r\n");
        if (idx !== -1) {
          cleanup();
          const statusLine = buf.subarray(0, buf.indexOf("\r\n")).toString("latin1");
          const rest = buf.subarray(idx + 4);
          if (rest.length > 0) sock.unshift(rest);
          if (!/^HTTP\/1\.[01]\s+200\b/.test(statusLine)) {
            reject(new Error(`Upstream proxy rejected CONNECT: ${statusLine}`));
          } else {
            resolve();
          }
        } else if (buf.length > 65536) {
          cleanup();
          reject(new Error("Upstream proxy header too large"));
        }
      }
      function onErr(err) {
        cleanup();
        reject(err);
      }
      function onClose() {
        cleanup();
        reject(new Error("Upstream proxy closed during CONNECT"));
      }
      sock.on("data", onData);
      sock.on("error", onErr);
      sock.on("close", onClose);
    });
    return sock;
  } catch (err) {
    sock.destroy();
    throw err;
  }
}

function splitHostPort(authority, defaultPort = 443) {
  if (authority.startsWith("[")) {
    const end = authority.indexOf("]");
    if (end !== -1) {
      const host = authority.slice(1, end);
      const rest = authority.slice(end + 1);
      const port = rest.startsWith(":") ? Number.parseInt(rest.slice(1), 10) : defaultPort;
      return { host, port: Number.isFinite(port) ? port : defaultPort };
    }
  }
  const idx = authority.lastIndexOf(":");
  if (idx > 0) {
    const port = Number.parseInt(authority.slice(idx + 1), 10);
    if (Number.isFinite(port)) {
      return { host: authority.slice(0, idx), port };
    }
  }
  return { host: authority, port: defaultPort };
}

export class ProxyBridge {
  constructor(upstream) {
    this.upstream = { ...upstream };
    this.server = null;
    this.port = 0;
    this._sockets = new Set();
  }

  get url() {
    return `http://127.0.0.1:${this.port}`;
  }

  async start() {
    const server = http.createServer((req, res) => {
      this._handleHttpRequest(req, res).catch(() => {
        if (!res.headersSent) {
          res.writeHead(502, { "Content-Type": "text/plain" });
        }
        res.end("Bad Gateway");
      });
    });

    server.on("connect", (req, clientSock, head) => {
      this._sockets.add(clientSock);
      clientSock.once("close", () => this._sockets.delete(clientSock));
      this._handleConnect(req, clientSock, head).catch(() => {
        if (!clientSock.destroyed) {
          clientSock.end("HTTP/1.1 502 Bad Gateway\r\n\r\n");
        }
      });
    });

    await new Promise((resolve, reject) => {
      server.once("error", reject);
      server.listen(0, "127.0.0.1", () => {
        server.off("error", reject);
        resolve();
      });
    });

    const addr = server.address();
    this.server = server;
    this.port = typeof addr === "object" && addr ? addr.port : 0;
    return this;
  }

  async _handleConnect(req, clientSock, head) {
    const { host, port } = splitHostPort(req.url || "", 443);
    const upstreamSock =
      this.upstream.protocol === "socks5"
        ? await openSocks5Tunnel(this.upstream, host, port)
        : await openHttpUpstreamTunnel(this.upstream, host, port);

    this._sockets.add(upstreamSock);
    upstreamSock.once("close", () => this._sockets.delete(upstreamSock));

    clientSock.write("HTTP/1.1 200 Connection Established\r\n\r\n");
    if (head && head.length > 0) {
      upstreamSock.write(head);
    }
    clientSock.pipe(upstreamSock);
    upstreamSock.pipe(clientSock);

    const teardown = () => {
      clientSock.destroy();
      upstreamSock.destroy();
    };
    clientSock.on("error", teardown);
    upstreamSock.on("error", teardown);
  }

  async _handleHttpRequest(req, res) {
    const targetUrl = new URL(req.url);
    const targetPort = Number(targetUrl.port) || (targetUrl.protocol === "https:" ? 443 : 80);

    if (this.upstream.protocol === "socks5") {
      const upstreamSock = await openSocks5Tunnel(this.upstream, targetUrl.hostname, targetPort);
      this._sockets.add(upstreamSock);
      upstreamSock.once("close", () => this._sockets.delete(upstreamSock));

      const proxyReq = http.request(
        {
          createConnection: () => upstreamSock,
          method: req.method,
          host: targetUrl.hostname,
          port: targetPort,
          path: targetUrl.pathname + targetUrl.search,
          headers: { ...req.headers, host: targetUrl.host },
        },
        (proxyRes) => {
          res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
          proxyRes.pipe(res);
        },
      );
      proxyReq.on("error", () => {
        if (!res.headersSent) res.writeHead(502);
        res.end("Bad Gateway");
      });
      req.pipe(proxyReq);
      return;
    }

    const headers = { ...req.headers };
    if (this.upstream.username || this.upstream.password) {
      headers["proxy-authorization"] = basicAuthHeader(this.upstream.username, this.upstream.password);
    }
    const proxyReq = http.request(
      {
        host: this.upstream.host,
        port: this.upstream.port,
        method: req.method,
        path: req.url,
        headers,
      },
      (proxyRes) => {
        res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
        proxyRes.pipe(res);
      },
    );
    proxyReq.on("error", () => {
      if (!res.headersSent) res.writeHead(502);
      res.end("Bad Gateway");
    });
    req.pipe(proxyReq);
  }

  async close() {
    for (const s of this._sockets) {
      try {
        s.destroy();
      } catch {
        // ignore
      }
    }
    this._sockets.clear();
    if (this.server) {
      const srv = this.server;
      this.server = null;
      await new Promise((resolve) => srv.close(() => resolve()));
    }
  }
}

export async function resolveProxy(proxyUrl) {
  const raw = String(proxyUrl || "").trim();
  if (!raw) {
    return { proxyServer: "", bridge: null };
  }
  const normalized = raw.includes("://") ? raw : `http://${raw}`;
  const parsed = new URL(normalized);
  let protocol = parsed.protocol.replace(/:$/, "").toLowerCase();
  if (protocol === "socks5h") protocol = "socks5";
  if (!["http", "https", "socks5"].includes(protocol)) {
    throw new Error(`Unsupported proxy protocol: ${protocol} (expected http, https, or socks5)`);
  }
  const host = parsed.hostname;
  if (!host) {
    throw new Error(`Invalid proxy URL (missing host): ${proxyUrl}`);
  }
  const port = Number(parsed.port) || (protocol === "socks5" ? 1080 : protocol === "https" ? 443 : 8080);
  const username = parsed.username ? decodeURIComponent(parsed.username) : "";
  const password = parsed.password ? decodeURIComponent(parsed.password) : "";

  if (username || password || protocol === "https") {
    const bridge = await new ProxyBridge({ protocol, host, port, username, password }).start();
    return { proxyServer: bridge.url, bridge };
  }
  const hostFmt = host.includes(":") ? `[${host}]` : host;
  return { proxyServer: `${protocol}://${hostFmt}:${port}`, bridge: null };
}
