import {
  test,
  expect,
  type Page
} from "@playwright/test";


type Role = "administrator" | "researcher";


async function mockBackend(
  page: Page,
  role: Role = "researcher"
) {

  let authenticated = false;

  await page.route("**/*", async route => {

    const request = route.request();

    const url = new URL(request.url());

    const externalApi =
      url.port === "8000" &&
      (
        url.hostname === "127.0.0.1" ||
        url.hostname === "localhost"
      );

    const proxiedApi =
      url.pathname.startsWith("/api/");

    if (!externalApi && !proxiedApi) {

      await route.continue();

      return;

    }

    const path = url.pathname.replace(
      /^\/api(?=\/)/,
      ""
    );

    const user = {
      id: 1,
      username: "synthetic-user",
      role,
      active: true
    };

    const respond = (
      json: unknown,
      status = 200
    ) => route.fulfill({

      status,

      contentType: "application/json",

      headers: {

        "Access-Control-Allow-Origin":
          "http://127.0.0.1:5174",

        "Access-Control-Allow-Headers":
          "authorization,content-type",

        "Access-Control-Allow-Methods":
          "GET,POST,DELETE,PATCH,PUT,OPTIONS"

      },

      body: JSON.stringify(json)

    });

    if (request.method() === "OPTIONS") {

      await respond({}, 200);

      return;

    }

    if (path === "/auth/login") {

      const credentials = request.postDataJSON();

      if (
        credentials.username !== "synthetic-user" ||
        credentials.password !== "Synthetic-Test-Password"
      ) {

        await respond(
          { detail: "Invalid username or password" },
          401
        );

        return;

      }

      authenticated = true;

      await respond({

        access_token: "synthetic-browser-token",

        expires_in: 3600,

        user

      });

      return;

    }

    if (!authenticated) {

      await respond(
        { detail: "Authentication required" },
        401
      );

      return;

    }

    if (path === "/auth/logout") {

      authenticated = false;

      await respond({
        status: "logged_out"
      });

      return;

    }

    if (path === "/auth/me") {

      await respond(user);

      return;

    }

    if (path === "/auth/users") {

      await respond(
        role === "administrator"
          ? [user]
          : { detail: "Forbidden" },
        role === "administrator" ? 200 : 403
      );

      return;

    }

    if (path === "/health") {

      await respond({

        status: "online",

        index_ready: true,

        index_files: {}

      });

      return;

    }

    if (path === "/stats") {

      await respond({

        medical_pdfs: 0,

        indexed_documents: 0,

        indexed_chunks: 0,

        indexed_pages: 0,

        queries: {

          total_queries: 0,

          generated_answers: 0,

          insufficient_evidence: 0,

          average_latency: null,

          average_retrieval_latency: null,

          average_generation_latency: null,

          helpful: 0,

          not_helpful: 0

        },

        health: {
          status: "online",
          index_ready: true,
          index_files: {}
        },

        recent_activity: []

      });

      return;

    }

    if (path === "/document-manager/status") {

      await respond({

        state: "idle",

        stage: "idle",

        message: "Synthetic test"

      });

      return;

    }

    await respond([]);

  });

}


async function login(page: Page) {

  await page.goto("/");

  await page.getByLabel(
    "Username",
    { exact: true }
  ).fill("synthetic-user");

  await page.getByLabel(
    "Password",
    { exact: true }
  ).fill("Synthetic-Test-Password");

  await page.getByRole(
    "button",
    { name: "Sign in", exact: true }
  ).click();

}


test("Login screen protects the application", async ({ page }) => {

  await mockBackend(page);

  await page.goto("/history");

  await expect(
    page.getByRole(
      "heading",
      { name: "Sign in", exact: true }
    )
  ).toBeVisible();

});


test("Invalid credentials display an error", async ({ page }) => {

  await mockBackend(page);

  await page.goto("/");

  await page.getByLabel(
    "Username",
    { exact: true }
  ).fill("wrong-user");

  await page.getByLabel(
    "Password",
    { exact: true }
  ).fill("wrong-password");

  await page.getByRole(
    "button",
    { name: "Sign in", exact: true }
  ).click();

  await expect(
    page.getByRole("alert")
  ).toContainText("Invalid username or password");

});


test("Researcher login succeeds", async ({ page }) => {

  await mockBackend(page, "researcher");

  await login(page);

  await expect(
    page.getByRole(
      "button",
      { name: "Sign out", exact: true }
    )
  ).toBeVisible();

  await expect(
    page.getByRole(
      "button",
      { name: "Administration", exact: true }
    )
  ).toHaveCount(0);

});


test("Administrator can open account management", async ({ page }) => {

  await mockBackend(page, "administrator");

  await login(page);

  await page.getByRole(
    "button",
    { name: "Administration", exact: true }
  ).click();

  await expect(
    page.getByRole(
      "heading",
      { name: "Account administration" }
    )
  ).toBeVisible();

});


test("Logout returns to authentication screen", async ({ page }) => {

  await mockBackend(page);

  await login(page);

  await page.getByRole(
    "button",
    { name: "Sign out", exact: true }
  ).click();

  await expect(
    page.getByRole(
      "heading",
      { name: "Sign in", exact: true }
    )
  ).toBeVisible();

});


test("Browser reload clears in-memory authentication", async ({ page }) => {

  await mockBackend(page);

  await login(page);

  await expect(
    page.getByRole(
      "button",
      { name: "Sign out", exact: true }
    )
  ).toBeVisible();

  await page.reload();

  await expect(
    page.getByRole(
      "heading",
      { name: "Sign in", exact: true }
    )
  ).toBeVisible();

});
