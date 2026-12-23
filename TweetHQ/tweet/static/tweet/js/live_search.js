document.querySelectorAll("[data-live-search]").forEach((form) => {
    const input = form.querySelector('[name="q"]');
    const panel = form.querySelector("[data-live-search-results]");

    if (!input || !panel) return;

    const status = panel.querySelector("[data-status]");
    const list = panel.querySelector("[data-results]");

    if (!status || !list) return;

    let timer;
    let controller;
    let requestId = 0;

    input.addEventListener("input", () => {
        clearTimeout(timer);
        controller?.abort();

        const currentId = ++requestId;
        const query = input.value.trim();

        list.replaceChildren();
        panel.hidden = !query;

        if (query.length < 2) {
            status.textContent = "Type at least 2 characters.";
            return;
        }

        if (query.length > 100) {
            status.textContent = "Search query is too long.";
            return;
        }

        status.textContent = "Searching...";

        timer = setTimeout(async () => {
            controller = new AbortController();

            const url = new URL(
                form.dataset.searchApi,
                window.location.origin
            );

            url.searchParams.set("q", query);

            try {
                const response = await fetch(url, {
                    signal: controller.signal
                });

                if (!response.ok) {
                    throw new Error("Search failed");
                }

                const data = await response.json();

                if (currentId !== requestId) return;

                for (const tweet of data.results) {
                    const item = document.createElement("li");
                    const link = document.createElement("a");
                
                    link.href = tweet.url;
                
                    link.className =
                        "d-block py-2 link-body-emphasis text-decoration-none";
                
                    link.textContent =
                        `@${tweet.username}: ${tweet.text}`;
                
                    item.className = "border-bottom";
                
                    item.appendChild(link);
                    list.appendChild(item);
                }

                status.textContent = data.results.length
                    ? (data.has_more
                        ? "Showing 10 results. Press Enter to see more."
                        : `${data.results.length} results found.`)
                    : "No matching tweets found.";

            } catch (error) {
                if (error.name === "AbortError") return;
                if (currentId !== requestId) return;

                status.textContent = "Search unavailable. Try again.";
            }
        }, 300);
   });
});