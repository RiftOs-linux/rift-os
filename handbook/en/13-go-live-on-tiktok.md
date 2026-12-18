# Go live on TikTok from Rift

The sure way is **OBS Studio for Rift**: it captures your screen, your games,
your camera and your microphone, and sends them to TikTok. TikTok's own app,
TikTok LIVE Studio, installs on Rift but is not ready yet (see the end of this
page).

## What you need

- A TikTok account that is allowed to go live from a computer. TikTok decides
  this, not Rift. Accounts that can do it find **LIVE Producer** on TikTok's
  website: it gives a **Server URL** and a **Stream key** for each live.
- **OBS Studio** from the Store (Start → Store, search "OBS"). If you
  double-click the Windows installer of OBS instead, Rift offers this version
  first: take it.

## Set it up once

1. Open OBS Studio. If it offers its setup wizard, choose to optimize it for
   streaming.
2. TikTok is vertical: in **Settings → Video**, set both the base and output
   resolution to **1080x1920** (or 720x1280 on a modest PC).
3. In **Sources**, press **+** and add what you want to show:
   - **Screen Capture (PipeWire)** for a screen or a window. Rift asks which
     one to share; tick "Allow restoring" to skip the question next time.
   - **Video Capture Device (PipeWire)** for your camera.
   - Your microphone and the PC's sound are already in the **Audio Mixer**.

## Each time you go live

1. On TikTok's website, open **LIVE Producer**, fill in your live's details,
   and copy the **Server URL** and the **Stream key**.
2. In OBS: **Settings → Stream**, service **Custom...**, paste the Server URL
   in **Server** and the key in **Stream Key**, then **OK**.
3. Press **Start Streaming** in OBS, then start the live in LIVE Producer.
4. To stop, end the live in LIVE Producer, then press **Stop Streaming** in
   OBS.

Never show or share the stream key: anyone who has it can stream to your
account until it changes.

## If something goes wrong

- **Black capture**: remove the source and add it again, and pick the screen
  or window in Rift's question.
- **Choppy stream**: in **Settings → Output**, lower the video bitrate (for
  example 3000 Kbps), or the resolution to 720x1280.
- **No sound from the PC or the microphone**: check the **Audio Mixer** in
  OBS and Rift's sound settings.

## TikTok LIVE Studio (TikTok's app)

It downloads from TikTok's page and installs with a double-click, like any
Windows program. In Rift's tests so far, on a machine without a graphics
card, it stays on its start screen ("Preparing your studio…") and does not
reach its sign-in window. Until that is fixed, use OBS Studio as above. If it
works on your PC, tell us: see [Reporting a problem](06-report-a-bug.md).
