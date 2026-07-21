const ENDPOINT = "http://127.0.0.1:8765/local-auth/douyin";
const tokenInput = document.getElementById("token");
const connectButton = document.getElementById("connect");
const status = document.getElementById("status");

connectButton.addEventListener("click", async () => {
  const token = tokenInput.value.trim();
  if (!token) {
    status.textContent = "请先输入一次性令牌";
    return;
  }

  connectButton.disabled = true;
  status.textContent = "正在连接本机服务…";
  let cookie = "";
  try {
    const cookies = await chrome.cookies.getAll({ domain: ".douyin.com" });
    cookie = cookies.map(({ name, value }) => `${name}=${value}`).join("; ");
    if (!cookie) {
      throw new Error("当前 Chrome 中没有找到抖音登录态");
    }
    const response = await fetch(ENDPOINT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Douyin-Bridge-Token": token,
      },
      body: JSON.stringify({ cookie }),
    });
    if (!response.ok) {
      throw new Error("连接失败，请重新启动登录桥并使用新令牌");
    }
    status.textContent = "登录态已连接，可以运行视频分析";
  } catch (error) {
    status.textContent = error instanceof Error ? error.message : "连接失败";
  } finally {
    cookie = "";
    tokenInput.value = "";
    connectButton.disabled = false;
  }
});
