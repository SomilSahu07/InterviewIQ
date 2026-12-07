export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const read = method === "GET" && ["/profile", "/dashboard"].includes(path);
  for (let attempt = 0; ; attempt++) {
    const res = await fetch("/api/v1" + path, {
      method,
      signal: read ? AbortSignal.timeout(12000) : undefined,
      cache: "no-store",
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    }).catch(() => null);
    if (!res || [502, 503, 504].includes(res.status)) {
      if (read && attempt < 2) {
        await new Promise((resolve) =>
          setTimeout(resolve, 750 * (attempt + 1)),
        );
        continue;
      }
      throw Error("Could not reach InterviewIQ. Please try again.");
    }
    let data;
    try {
      data = await res.json();
    } catch {
      throw Error("The API is unavailable. Please try again.");
    }
    if (!res.ok) {
      if (res.status === 401) throw Error("Please sign in.");
      throw Error(
        typeof data.detail === "string"
          ? data.detail
          : Array.isArray(data.detail)
            ? data.detail.map((x: { msg: string }) => x.msg).join(". ")
            : "Unable to complete this request.",
      );
    }
    return data;
  }
}
