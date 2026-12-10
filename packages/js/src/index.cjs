"use strict";

const pkg = require("../package.json");

let modPromise = null;
function loadEsm() {
  if (!modPromise) {
    modPromise = import("./index.mjs");
  }
  return modPromise;
}

module.exports = {
  VERSION: pkg.version,
  async launchBrowser(options) {
    const m = await loadEsm();
    return m.launchBrowser(options);
  },
  async installKernel(version, options) {
    const m = await loadEsm();
    return m.installKernel(version, options);
  },
  async ensureKernel(version, options) {
    const m = await loadEsm();
    return m.ensureKernel(version, options);
  },
  async resolveKernel(version) {
    const m = await loadEsm();
    return m.resolveKernel(version);
  },
  async discoverInstalledKernels() {
    const m = await loadEsm();
    return m.discoverInstalledKernels();
  },
  async resolveProxy(proxyUrl) {
    const m = await loadEsm();
    return m.resolveProxy(proxyUrl);
  },
};
