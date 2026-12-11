export async function fetchCatalogue() {
  const response = await fetch("/api/catalogue");
  if (!response.ok) {
    throw new Error(`Le catalogue a répondu ${response.status}.`);
  }
  return response.json();
}

export async function fetchTemplate(categoryId, code) {
  const response = await fetch(
    `/api/catalogue/${encodeURIComponent(categoryId)}/sub-categories/${encodeURIComponent(code)}/template`,
  );
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.detail || `Le modèle a répondu ${response.status}.`);
  }
  return response.json();
}

export async function submitIntake(categoryId, code, values) {
  const response = await fetch(
    `/api/catalogue/${encodeURIComponent(categoryId)}/sub-categories/${encodeURIComponent(code)}/intake`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ values }),
    },
  );
  const payload = await response.json().catch(() => ({}));
  if (response.status === 422 && payload.detail?.missing) {
    const error = new Error(payload.detail.message);
    error.missing = payload.detail.missing;
    throw error;
  }
  if (!response.ok) {
    const detail = payload.detail;
    throw new Error(typeof detail === "string" ? detail : `La saisie a répondu ${response.status}.`);
  }
  return payload;
}

export async function generateDocument(categoryId, code, values) {
  const response = await fetch(
    `/api/catalogue/${encodeURIComponent(categoryId)}/sub-categories/${encodeURIComponent(code)}/generate`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ values }),
    },
  );
  const payload = await response.json().catch(() => ({}));
  if (response.status === 422 && payload.detail?.missing) {
    const error = new Error(payload.detail.message);
    error.missing = payload.detail.missing;
    throw error;
  }
  if (!response.ok) {
    const detail = payload.detail;
    throw new Error(typeof detail === "string" ? detail : `La génération a répondu ${response.status}.`);
  }
  return payload;
}

export async function draftProse(generationId, task, source, targetLanguage) {
  const response = await fetch(`/api/generations/${encodeURIComponent(generationId)}/prose`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ task, source, target_language: targetLanguage }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = payload.detail;
    throw new Error(typeof detail === "string" ? detail : `Le modèle local a répondu ${response.status}.`);
  }
  return payload;
}
