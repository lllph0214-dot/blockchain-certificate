const API_BASE = window.location.protocol === "file:" ? "http://127.0.0.1:8000" : window.location.origin;

const apiStatus = document.querySelector("#apiStatus");
const issueForm = document.querySelector("#issueForm");
const issueEmpty = document.querySelector("#issueEmpty");
const certificateCard = document.querySelector("#certificateCard");
const certificateId = document.querySelector("#certificateId");
const certificateHash = document.querySelector("#certificateHash");
const txHash = document.querySelector("#txHash");
const qrcode = document.querySelector("#qrcode");
const verifyForm = document.querySelector("#verifyForm");
const verifyId = document.querySelector("#verifyId");
const verifyResult = document.querySelector("#verifyResult");
const scanButton = document.querySelector("#scanButton");
const stopScanButton = document.querySelector("#stopScanButton");
const scanner = document.querySelector("#scanner");

let stream = null;
let scanTimer = null;

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "請求失敗");
  }
  return data;
}

async function checkApi() {
  try {
    const data = await request("/api/health");
    const mode = data.blockchain_mode === "sepolia" ? "Sepolia" : "Demo";
    apiStatus.textContent = `API 已連線｜${mode}`;
    apiStatus.className = "status-pill ok";
  } catch {
    apiStatus.textContent = "API 未啟動";
    apiStatus.className = "status-pill error";
  }
}

function buildVerifyUrl(id) {
  const url = new URL(window.location.href);
  url.searchParams.set("verify", id);
  return url.toString();
}

function buildTxText(tx, mode) {
  if (!tx) return "";
  if (mode === "sepolia" && tx.startsWith("0x")) {
    return `Sepolia 交易：${tx}\nhttps://sepolia.etherscan.io/tx/${tx}`;
  }
  return tx;
}

function renderQr(id) {
  qrcode.innerHTML = "";
  if (typeof QRCode === "undefined") {
    const link = document.createElement("a");
    link.href = buildVerifyUrl(id);
    link.textContent = "開啟查驗連結";
    qrcode.appendChild(link);
    return;
  }

  new QRCode(qrcode, {
    text: buildVerifyUrl(id),
    width: 160,
    height: 160,
    correctLevel: QRCode.CorrectLevel.H,
  });
}

function showCertificate(data) {
  issueEmpty.classList.add("hidden");
  certificateCard.classList.remove("hidden");
  certificateId.textContent = data.id;
  certificateHash.textContent = data.certificate_hash;
  txHash.textContent = buildTxText(data.tx_hash, data.chain_mode);
  renderQr(data.id);
}

function showVerifyResult(data) {
  verifyResult.className = data.valid ? "verify-result valid" : "verify-result invalid";
  if (!data.valid) {
    verifyResult.textContent = data.message;
    return;
  }

  const lines = [
    data.message,
    `模式：${data.chain_mode || "demo"}`,
    `證書 ID：${data.id}`,
    `姓名：${data.student_name || "鏈上資料未包含姓名"}`,
    `證書：${data.certificate_name || "鏈上資料未包含證書名稱"}`,
    `日期：${data.issue_date || "鏈上資料未包含日期"}`,
    `發證單位：${data.issuer || ""}`,
    `Hash：${data.certificate_hash}`,
  ];

  if (data.tx_hash) {
    lines.push(`交易紀錄：${data.tx_hash}`);
    if (data.chain_mode === "sepolia" && data.tx_hash.startsWith("0x")) {
      lines.push(`Etherscan：https://sepolia.etherscan.io/tx/${data.tx_hash}`);
    }
  }

  verifyResult.textContent = lines.join("\n");
}

async function verifyById(id) {
  const cleanId = id.trim().toUpperCase();
  if (!cleanId) return;
  verifyId.value = cleanId;
  const data = await request(`/api/verify/${encodeURIComponent(cleanId)}`);
  showVerifyResult(data);
}

issueForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(issueForm);
  const payload = Object.fromEntries(formData.entries());

  try {
    const data = await request("/api/certificates", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    showCertificate(data);
    await verifyById(data.id);
  } catch (error) {
    alert(error.message);
  }
});

verifyForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await verifyById(verifyId.value);
  } catch (error) {
    showVerifyResult({ valid: false, message: error.message });
  }
});

async function stopScanner() {
  if (scanTimer) {
    clearInterval(scanTimer);
    scanTimer = null;
  }
  if (stream) {
    stream.getTracks().forEach((track) => track.stop());
    stream = null;
  }
  scanner.classList.add("hidden");
}

async function startScanner() {
  if (!("BarcodeDetector" in window)) {
    alert("此瀏覽器不支援內建 QR 掃描，請直接輸入證書 ID。");
    return;
  }

  stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
  scanner.srcObject = stream;
  scanner.classList.remove("hidden");
  await scanner.play();

  const detector = new BarcodeDetector({ formats: ["qr_code"] });
  scanTimer = setInterval(async () => {
    const codes = await detector.detect(scanner);
    if (!codes.length) return;

    const scannedUrl = new URL(codes[0].rawValue);
    const id = scannedUrl.searchParams.get("verify") || codes[0].rawValue;
    await stopScanner();
    await verifyById(id);
  }, 700);
}

scanButton.addEventListener("click", () => {
  startScanner().catch((error) => alert(error.message));
});

stopScanButton.addEventListener("click", stopScanner);

const autoVerifyId = new URLSearchParams(window.location.search).get("verify");
if (autoVerifyId) {
  verifyById(autoVerifyId).catch(() => {
    showVerifyResult({ valid: false, message: "自動查驗失敗，請確認 API 已啟動。" });
  });
}

checkApi();

