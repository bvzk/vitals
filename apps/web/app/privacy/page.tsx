import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Garmin MCP privacy notice | Vitals",
  description: "how the personal Vitals Garmin MCP integration handles sign-in and health data."
};

export default function Privacy() {
  return <main style={{ maxWidth: 800, lineHeight: 1.7 }}>
    <a href="/">Vitals</a>
    <h1>Garmin MCP privacy notice</h1>
    <p>last updated 29 November 2026</p>
    <p>Vitals is Eugene Bevziuk&apos;s personal health project. this notice covers its Garmin MCP integration at vitals.bvzk.io/mcp. it is intended for the owner&apos;s use through an authorized ChatGPT connection.</p>
    <h2>sign-in</h2>
    <p>Google provides basic identity information, including name, email address and profile information, to Auth0 for authentication. Vitals does not request access to Gmail, Google Drive, Google Calendar or other Google account content. Auth0 manages the login identity, consent and OAuth tokens. the MCP server checks the token signature, issuer, audience, expiry, owner identity, approved client and health:read permission before allowing a request.</p>
    <h2>Garmin data and ChatGPT</h2>
    <p>when the owner requests a tool, the MCP service on the Vitals VPS reads the requested records from Garmin using the owner&apos;s Garmin Personal API key. records can include health measurements, sleep, activity, body measurements, hydration and nutrition where available in Garmin. tool results are returned to the authorized ChatGPT connection for the requested analysis. this integration provides read access and does not modify Garmin records.</p>
    <h2>storage and service providers</h2>
    <p>the MCP service does not persist health responses in its database or application logs. its temporary Garmin authentication cache is held in the container&apos;s memory-backed temporary filesystem and is cleared when the container stops. the Garmin API key is stored as a restricted file on the VPS. Auth0 retains identity and authentication records under its own policies. Cloudflare and the VPS process network requests and may retain request metadata in access or operational logs. OpenAI handles returned tool data and chat history under the owner&apos;s ChatGPT settings and OpenAI&apos;s policies. this notice does not describe storage by Garmin, Google, Auth0, Cloudflare or OpenAI as storage controlled by Vitals.</p>
    <h2>disconnecting and deletion</h2>
    <p>the owner can disconnect the app in ChatGPT and revoke its Auth0 authorization to stop token renewal. an already issued access token may remain valid for up to 15 minutes. stopping the MCP service blocks requests immediately. the Garmin API key can also be revoked in Garmin Connect. records held by Garmin, Auth0 or OpenAI must be managed through those services.</p>
    <h2>contact</h2>
    <p>for questions about this personal integration, contact <a href="mailto:bvzkeuge@gmail.com">bvzkeuge@gmail.com</a>.</p>
  </main>;
}
