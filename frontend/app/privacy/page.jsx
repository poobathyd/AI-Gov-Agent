export const metadata = {
  title: "Privacy — AIGovern",
  description: "What AIGovern collects, why, and how to ask us to stop using it.",
};

export default function PrivacyPage() {
  return (
    <div className="card legalpage">
      <h1>Privacy notice</h1>
      <p>
        AIGovern is a decision-support tool, not legal advice and not a compliance product.
        This notice describes what the running app collects. A local/dev install keeps data
        on the machine that hosts the backend.
      </p>

      <h2>What we collect</h2>
      <ul>
        <li><b>Instant scan:</b> the URL you enter is fetched so we can read public HTML. We do not store a lead from an instant scan.</li>
        <li><b>Email PDF:</b> if you ask us to email the report, we store a lead (email, scan URL/domain, detected sector/jurisdiction, score/risk).</li>
        <li><b>Account:</b> name, email, and a salted password hash (not the password itself).</li>
        <li><b>Assessment profile:</b> the institution/entity answers you give (sector, size, and related profile fields) plus your gate/maturity responses.</li>
      </ul>

      <h2>Why</h2>
      <p>
        To run the public-HTML scan, to email a PDF you requested, to keep your assessments
        private to your account, and to honour unsubscribe/erasure requests. We do not sell data.
      </p>

      <h2>Who else might see a PDF send</h2>
      <p>
        If SMTP is configured (for example Brevo or another provider), that provider delivers
        the scan PDF you asked for. Until SMTP is configured, the app can save the PDF on the
        server instead of sending mail.
      </p>

      <h2>Unsubscribe and erasure</h2>
      <p>
        Use the unsubscribe link in a scan email, or the <a href="/unsubscribe">unsubscribe page</a>.
        A valid link adds your address to a suppression list (so we do not email you again) and
        deletes stored lead records for that address. We do not list a DPO mailbox in this project.
      </p>

      <p className="pagefoot">
        Decision-support, not legal advice. <a href="/">Home</a> · <a href="/unsubscribe">Unsubscribe</a>
      </p>
    </div>
  );
}
