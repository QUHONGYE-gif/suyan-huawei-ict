"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  let cloud = false, token = "", obs = false;
  const request = async (path, body) => {
    const headers = {};
    if (token) headers.Authorization = "Bearer " + token;
    if (body) headers["Content-Type"] = "application/json";
    const response = await fetch("./api/engine/" + path, {
      method: body ? "POST" : "GET",
      headers,
      body: body ? JSON.stringify(body) : undefined,
      redirect: "error",
    });
    if (!response.ok) {
      const result = await response.json();
      throw Error(typeof result.error === "string" ? result.error : result.error?.message || "引擎请求失败");
    }
    return response;
  };
  const api = async (path, body) => (await request(path, body)).json();
  let declaration,
    timer,
    clientRef,
    pendingPayload,
    pending = false;
  let saved = [];
  const states = {
    accepted: "已接收",
    submitted: "等待运行",
    running: "运行中",
    finished: "已完成",
    failed: "失败",
  };
  const actions = {
    reuse: "复用已有结果",
    rerun: "重新计算",
    new_sample: "更换种子采样",
  };
  const element = (tag, value) => {
    const node = document.createElement(tag);
    node.textContent = value;
    return node;
  };
  const history = () => {
    $("history").replaceChildren(
      ...saved
        .slice(-12)
        .reverse()
        .map((id) => {
          const li = element("li", ""),
            a = element("a", id);
          a.href = "#" + id;
          li.append(a);
          return li;
        }),
    );
  };
  const renderFields = (group) => {
    Object.entries(declaration.parameters[group]).forEach(([name, rule]) => {
      const label = element("label", rule.label || name),
        input = document.createElement(rule.enum ? "select" : "input");
      input.name = group + "." + name;
      if (rule.enum)
        rule.enum.forEach((value) => {
          const option = element("option", value);
          option.value = value;
          input.append(option);
        });
      else
        input.type =
          rule.type === "boolean"
            ? "checkbox"
            : ["integer", "number"].includes(rule.type)
              ? "number"
              : "text";
      input.step = rule.type === "integer" ? "1" : "any";
      if (rule.minimum !== undefined) input.min = rule.minimum;
      if (rule.maximum !== undefined) input.max = rule.maximum;
      input.required = rule.required;
      const value = declaration.example.params[group][name] ?? rule.default;
      if (rule.type === "boolean") input.checked = !!value;
      else input.value = value ?? "";
      label.append(input);
      $(group).append(label);
    });
  };
  const values = (group) =>
    Object.fromEntries(
      Object.entries(declaration.parameters[group]).map(([name, rule]) => {
        const input = document.querySelector(`[name="${group}.${name}"]`);
        return [
          name,
          rule.type === "boolean"
            ? input.checked
            : ["number", "integer"].includes(rule.type)
              ? Number(input.value)
              : input.value,
        ];
      }),
    );
  function artifactControls(id, uid, port, receipt) {
    const row = element("div", "");
    row.className = "artifact";
    const details = element("small", "");
    const base = "requests/" + encodeURIComponent(id) + "/";
    function action(label, callback) {
      const button = element("button", label);
      button.type = "button";
      button.onclick = async () => {
        button.disabled = true;
        $("error").textContent = "";
        try { await callback(); }
        catch (error) { $("error").textContent = error.message; }
        finally { button.disabled = false; }
      };
      row.append(button);
    }
    async function download(storage) {
      const response = await request(base + storage + "/" + encodeURIComponent(uid));
      const link = document.createElement("a");
      link.href = URL.createObjectURL(await response.blob());
      link.download = port + "-" + uid;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }
    action(port + " · 下载原文件", () => download("files"));
    if (receipt) {
      action("下载 OBS 副本", () => download("obs"));
      details.textContent = "已校验 · " + receipt.bytes + " B · SHA-256 " + receipt.sha256;
    } else if (obs) {
      action("归档到 OBS", async () => {
        if (!confirm("将所选产物复制到项目 OBS 桶并回读校验？可能产生存储和流量费用。")) return;
        const saved = await api(base + "obs/" + encodeURIComponent(uid), {});
        row.replaceWith(artifactControls(id, uid, port, saved));
      });
    }
    row.append(details);
    return row;
  }
  let view = 0;
  const show = async (id) => {
    clearTimeout(timer);
    const current = ++view;
    $("source").hidden = true;
    $("outputs").replaceChildren();
    $("status").textContent = "正在读取实验…";
    $("error").textContent = "";
    try {
      const status = await api("requests/" + encodeURIComponent(id));
      if (current !== view) return;
      const dl = document.createElement("dl");
      const facts = [
        ["状态", states[status.state]],
        ["请求", status.request_id],
        ["执行方式", actions[status.decision?.action] || "等待决定"],
        ["理由", status.decision?.reason_text || "—"],
        ["实际种子", status.effective?.seed ?? "—"],
        ["过程 UUID", status.process?.uuid || "—"],
        ["复用来源", status.cached_from || "—"],
        ["模型身份", status.effective?.identity_digest || "身份未确定"],
        ["计算指纹", status.effective?.fingerprint || "等待计算"],
      ];
      if (status.status_source) {
        const source = { redis: "Redis 短期缓存", rds: "RDS 实验索引", engine: "引擎" };
        facts.push(["状态来源", source[status.status_source]]);
      }
      facts.forEach(([key, value]) =>
        dl.append(element("dt", key), element("dd", String(value))),
      );
      $("status").replaceChildren(dl);
      if (status.stale) $("status").append(element("p", "引擎暂不可用，显示上次同步的进度。"));
      if (status.error) $("status").append(element("p", status.error.message));
      $("outputs").replaceChildren();
      if (status.outputs) {
        $("outputs").append(element("h2", "产物"));
        for (const [port, uuid] of Object.entries(
          status.outputs.artifacts || {},
        )) {
          if (cloud) {
            $("outputs").append(artifactControls(id, uuid, port, status.archived?.[uuid]));
            continue;
          }
          const link = element("a", port + " · 下载");
          link.href = "./api/engine/files/" + uuid;
          link.style.display = "block";
          $("outputs").append(link);
        }
      }
      if (!["finished", "failed"].includes(status.state)) {
        timer = setTimeout(() => show(id), 4000);
      }
      if (status.stale) return;
      const decisions = await api(
        "decisions?request_id=" + encodeURIComponent(id),
      );
      const provenance = status.process
        ? await api("nodes/" + status.process.uuid)
        : null;
      if (current !== view) return;
      $("source").hidden = false;
      $("provenance").textContent = JSON.stringify(
        { decisions: decisions.records, provenance },
        null,
        2,
      );
    } catch (error) {
      if (current === view) {
        if (!$("status").querySelector("dl")) $("status").textContent = "暂时无法读取实验";
        $("error").textContent = error.message;
      }
    }
  };
  $("workflow").onchange = () => {
    $("filter").hidden = $("workflow").value !== "mpnn_filter";
  };
  $("form").onsubmit = async (event) => {
    event.preventDefault();
    if (pending) return;
    pending = true;
    $("submit").disabled = true;
    $("error").textContent = "";
    clientRef ||= crypto.randomUUID();
    try {
      if (!pendingPayload) {
        const file = $("pdb").files[0];
        if (!file || file.size > 1024 * 1024)
          throw Error("请选择不超过 1 MiB 的 PDB 文件");
        const upload = await api("uploads", {
          filename: file.name,
          content: await file.text(),
        });
        const workflow = $("workflow").value;
        const payload = {
          schema_version: "ai4s-request-1",
          client_ref: clientRef,
          requester: { member_id: "qhy", display_name: "曲鸿烨" },
          declaration: {
            task_id: declaration.task_id,
            version: declaration.version,
          },
          workflow,
          inputs: { pdb_file: { source: "upload", upload_id: upload.upload_id } },
          params: { inference: values("inference") },
          reuse_policy: $("policy").value,
        };
        if (workflow === "mpnn_filter") payload.params.filter = values("filter");
        pendingPayload = payload;
      }
      const status = await api("requests", pendingPayload);
      if (status.index_pending) {
        throw Error("引擎已接收 " + status.request_id + "，索引写入失败。请保持页面不变并重试原提交。");
      }
      clientRef = null;
      pendingPayload = null;
      if (!saved.includes(status.request_id)) saved.push(status.request_id);
      if (!cloud) localStorage.setItem(
        "ai4s-engine-requests",
        JSON.stringify(saved.slice(-30)),
      );
      history();
      if (location.hash === "#" + status.request_id) await show(status.request_id);
      else location.hash = status.request_id;
    } catch (error) {
      $("error").textContent = error.message;
    } finally {
      pending = false;
      $("submit").disabled = false;
    }
  };
  window.addEventListener("hashchange", () => {
    if (location.hash.startsWith("#req-")) show(location.hash.slice(1));
  });
  async function start() {
    history();
    $("workspace").hidden = false;
    if (location.hash.startsWith("#req-")) show(location.hash.slice(1));
    try {
      const [, decl] = await Promise.all([api("health"), api("declarations/proteinmpnn/1")]);
      declaration = decl;
      renderFields("inference");
      renderFields("filter");
      $("health").textContent = "引擎已连接";
      $("submit").disabled = false;
    } catch (error) {
      $("health").textContent = "引擎暂不可用";
      $("error").textContent = error.message;
    }
  }
  $("unlock").onsubmit = async (event) => {
    event.preventDefault();
    $("connect").disabled = true;
    token = $("access-token").value.trim();
    $("access-token").value = "";
    try {
      const index = await api("history");
      saved = index.requests.map(item => item.request_id).reverse();
      obs = index.obs;
      $("history-title").textContent = "项目历史 · RDS";
      $("unlock").hidden = true;
      await start();
    } catch (error) {
      token = "";
      $("access-error").textContent = error.message;
    } finally {
      $("connect").disabled = false;
    }
  };
  api("access").then(async config => {
    cloud = config.cloud;
    if (cloud) {
      $("workspace").hidden = true;
      $("unlock").hidden = false;
      $("health").textContent = "等待项目授权";
    } else {
      saved = JSON.parse(localStorage.getItem("ai4s-engine-requests") || "[]");
      await start();
    }
  }).catch(error => {
    $("workspace").hidden = false;
    $("health").textContent = "工作台暂不可用";
    $("error").textContent = error.message;
  });
})();
