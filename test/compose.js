// Opens a compose window with recipients, text and two attachments.

const { MailServices } = ChromeUtils.importESModule("resource:///modules/MailServices.sys.mjs");

const fields = Cc["@mozilla.org/messengercompose/composefields;1"].createInstance(Ci.nsIMsgCompFields);
fields.to = "Anna Krueger <anna@example.com>, Max Weber <max@example.com>";
fields.cc = "Lena Hoffmann <lena@example.com>";
fields.subject = "Documents for the new project";
fields.body =
  "<p>Hi Anna,</p>" +
  "<p>the documents are attached. Let me know if anything is missing.</p>" +
  "<p>Best regards<br>Erika</p>";

for (const name of ["Proposal.pdf", "Schedule.ods"]) {
  const attachment = Cc["@mozilla.org/messengercompose/attachment;1"].createInstance(Ci.nsIMsgAttachment);
  attachment.name = name;
  attachment.url = "data:application/octet-stream,Test";
  attachment.size = 48213;
  fields.addAttachment(attachment);
}

const params = Cc["@mozilla.org/messengercompose/composeparams;1"].createInstance(Ci.nsIMsgComposeParams);
params.composeFields = fields;
params.identity = MailServices.accounts.defaultAccount.defaultIdentity;
params.type = Ci.nsIMsgCompType.New;
params.format = Ci.nsIMsgCompFormat.HTML;
MailServices.compose.OpenComposeWindowWithParams(null, params);
await sleep(5000);
