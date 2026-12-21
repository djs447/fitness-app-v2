import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";

import { routes } from "@/app/routes";
import { buildWorkout, serveSignedInSession } from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

function fitFile(name = "morning.fit", bytes = 64) {
  return new File([new Uint8Array(bytes)], name, {
    type: "application/octet-stream",
  });
}

afterEach(() => {
  vi.restoreAllMocks();
});

/**
 * Serves the upload and My Workouts after it, and records the fields each
 * upload puts in its form. The test DOM's File cannot be streamed through
 * Node's fetch, so the fields are recorded as they are added and the body
 * stays empty; the mock server never reads it.
 */
function serveUpload(answer?: () => Response) {
  const sent: Record<string, string | Blob>[] = [];
  let fields: Record<string, string | Blob> = {};
  vi.spyOn(FormData.prototype, "append").mockImplementation(
    (name: string, value: string | Blob) => {
      fields[name] = value;
    },
  );
  const processing = buildWorkout({
    processing_status: "processing",
    source: "fit_upload",
    activity_type: null,
    title: "",
    start_time: null,
    start_local: null,
    duration: null,
  });
  server.use(
    http.post("/api/workouts/uploads/", () => {
      sent.push(fields);
      fields = {};
      return answer?.() ?? HttpResponse.json(processing, { status: 201 });
    }),
    http.get("/api/workouts/mine/", () =>
      HttpResponse.json({ next: null, results: [processing] }),
    ),
    http.get(`/api/workouts/${String(processing.id)}/`, () =>
      HttpResponse.json(processing),
    ),
  );
  return sent;
}

describe("Uploading a .FIT file", () => {
  it("sends the file with its Visibility and zone, then shows it Processing", async () => {
    // FR-WKT-001
    serveSignedInSession();
    const sent = serveUpload();
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, "/workouts/upload");

    await user.upload(await screen.findByLabelText(".FIT file"), fitFile());
    await user.click(screen.getByRole("radio", { name: "Everyone" }));
    await user.click(screen.getByRole("button", { name: "Upload" }));

    expect(
      await screen.findByRole("heading", { name: "Processing your .FIT file" }),
    ).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/workouts");
    expect(
      screen.getByText("Your file is uploaded and being read."),
    ).toBeInTheDocument();
    const form = sent[0];
    expect(form?.visibility).toBe("everyone");
    expect(form?.time_zone).toBeTruthy();
    expect((form?.file as File | undefined)?.name).toBe("morning.fit");
  });

  it("starts at the User's Default Visibility", async () => {
    // FR-SOC-005
    serveSignedInSession();
    serveUpload();
    renderRoutes(routes, "/workouts/upload");

    expect(
      await screen.findByRole("radio", { name: "Followers" }),
    ).toBeChecked();
  });

  it("refuses a file that is not .FIT before sending it", async () => {
    // FR-WKT-006
    serveSignedInSession();
    const sent = serveUpload();
    const user = userEvent.setup({ applyAccept: false });
    renderRoutes(routes, "/workouts/upload");

    await user.upload(
      await screen.findByLabelText(".FIT file"),
      fitFile("notes.txt"),
    );
    await user.click(screen.getByRole("button", { name: "Upload" }));

    expect(
      await screen.findByText("That is not a .FIT file."),
    ).toBeInTheDocument();
    expect(sent).toEqual([]);
  });

  it("refuses a file over 25 MB before sending it", async () => {
    // FR-WKT-006
    serveSignedInSession();
    const sent = serveUpload();
    const user = userEvent.setup();
    renderRoutes(routes, "/workouts/upload");
    const big = fitFile();
    Object.defineProperty(big, "size", { value: 25 * 1024 * 1024 + 1 });

    await user.upload(await screen.findByLabelText(".FIT file"), big);
    await user.click(screen.getByRole("button", { name: "Upload" }));

    expect(
      await screen.findByText("That file is larger than 25 MB."),
    ).toBeInTheDocument();
    expect(sent).toEqual([]);
  });

  it("asks for a file when none is chosen", async () => {
    serveSignedInSession();
    serveUpload();
    const user = userEvent.setup();
    renderRoutes(routes, "/workouts/upload");

    await user.click(await screen.findByRole("button", { name: "Upload" }));

    expect(
      await screen.findByText("Choose a .FIT file to upload."),
    ).toBeInTheDocument();
  });

  it("shows why the server refused the file", async () => {
    // FR-WKT-006
    serveSignedInSession();
    serveUpload(() =>
      HttpResponse.json(
        { file: ["That is not a .FIT file."] },
        { status: 400 },
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/workouts/upload");

    await user.upload(await screen.findByLabelText(".FIT file"), fitFile());
    await user.click(screen.getByRole("button", { name: "Upload" }));

    expect(
      await screen.findByText("That is not a .FIT file."),
    ).toBeInTheDocument();
  });
});
