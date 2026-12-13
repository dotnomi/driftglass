// Fills the empty test profile with an account, mails, contacts and events.

const { MailServices } = ChromeUtils.importESModule("resource:///modules/MailServices.sys.mjs");
const { cal } = ChromeUtils.importESModule("resource:///modules/calendar/calUtils.sys.mjs");
const { CalEvent } = ChromeUtils.importESModule("resource:///modules/CalEvent.sys.mjs");

const FOLDERS = {
  Inbox: Ci.nsMsgFolderFlags.Inbox,
  Drafts: Ci.nsMsgFolderFlags.Drafts,
  Sent: Ci.nsMsgFolderFlags.SentMail,
  Archives: Ci.nsMsgFolderFlags.Archive,
  Junk: Ci.nsMsgFolderFlags.Junk,
  Trash: Ci.nsMsgFolderFlags.Trash,
  Projects: 0,
  Invoices: 0,
};

const MAILS = [
  { from: "Anna Krueger", subject: "Proposal for the new project", unread: true },
  { from: "Northwind Travel", subject: "Your booking confirmation" },
  { from: "Max Weber", subject: "Re: Meeting on Thursday", attachments: true, starred: true },
  { from: "City Utilities", subject: "Your invoice for November" },
  { from: "Lena Hoffmann", subject: "Photos from the weekend", unread: true },
  { from: "Build Server", subject: "Release 2.4 published" },
  { from: "Jonas Richter", subject: "Meeting minutes" },
  { from: "Town Library", subject: "Reminder: books due soon" },
  { from: "Sophie Braun", subject: "Birthday invitation" },
  { from: "IT Team", subject: "Maintenance window on Saturday" },
];

const CONTACTS = ["Anna Krueger", "Jonas Richter", "Lena Hoffmann", "Max Weber", "Sophie Braun"];

const EVENTS = [
  { title: "Planning", day: 0, hour: 9, length: 2 },
  { title: "Team sync", day: 1, hour: 11, length: 1 },
  { title: "Workshop", day: 2, hour: 10, length: 3 },
  { title: "Meeting", day: 3, hour: 15, length: 1 },
  { title: "Maintenance", day: 5, hour: 9, length: 1 },
];

function createAccount() {
  const accounts = MailServices.accounts;
  accounts.createLocalMailAccount();

  const server = accounts.createIncomingServer("erika", "localhost", "pop3");
  server.prettyName = "erika@example.com";
  server.port = 9;
  server.loginAtStartUp = false;
  server.doBiff = false;

  const identity = accounts.createIdentity();
  identity.email = "erika@example.com";
  identity.fullName = "Erika Example";

  const account = accounts.createAccount();
  account.incomingServer = server;
  account.addIdentity(identity);
  accounts.defaultAccount = account;
  return server.rootFolder;
}

async function createFolders(root) {
  for (const [name, flag] of Object.entries(FOLDERS)) {
    if (!root.containsChildNamed(name)) {
      root.createSubfolder(name, null);
      await sleep(300);
    }
    if (flag) {
      root.getChildNamed(name).setFlag(flag);
    }
  }
}

function mailSource(mail, index) {
  // Every mail is a few hours older than the one before
  const date = new Date();
  date.setHours(9, 30 - index * 318, 0, 0);

  const headers = [
    `X-Mozilla-Status: ${mail.unread ? "0000" : "0001"}`,
    "X-Mozilla-Status2: 00000000",
    `Message-ID: <mail${index}@example.com>`,
    `Date: ${date.toUTCString()}`,
    `From: ${mail.from} <contact${index}@example.com>`,
    "To: Erika Example <erika@example.com>",
    `Subject: ${mail.subject}`,
    "MIME-Version: 1.0",
  ];
  // The remote image makes Thunderbird show its "remote content blocked" notice
  const text = [
    "Content-Type: text/html; charset=UTF-8",
    "",
    "<p>Hi Erika,</p>",
    "<p>here are the documents we talked about. Just get in touch if you have any questions.</p>",
    `<p>Best regards<br>${mail.from}</p>`,
    mail.attachments ? '<img src="http://images.example.com/logo.png" width="1" height="1">' : "",
  ];
  if (!mail.attachments) {
    return [...headers, ...text, ""].join("\r\n");
  }

  return [
    ...headers,
    'Content-Type: multipart/mixed; boundary="part"',
    "",
    "--part",
    ...text,
    "--part",
    'Content-Type: application/pdf; name="Proposal.pdf"',
    'Content-Disposition: attachment; filename="Proposal.pdf"',
    "Content-Transfer-Encoding: base64",
    "",
    "JVBERi0xLjQK",
    "--part",
    'Content-Type: text/plain; name="Notes.txt"',
    'Content-Disposition: attachment; filename="Notes.txt"',
    "",
    "Hello",
    "--part--",
    "",
  ].join("\r\n");
}

function addMails(inbox) {
  MAILS.forEach((mail, index) => inbox.addMessage(mailSource(mail, index)));

  for (const message of inbox.messages) {
    const mail = MAILS.find(({ subject }) => message.subject && subject.endsWith(message.subject));
    message.markRead(!mail.unread);
    message.markFlagged(!!mail.starred);
  }
}

function addContacts() {
  for (const name of CONTACTS) {
    const card = Cc["@mozilla.org/addressbook/cardproperty;1"].createInstance(Ci.nsIAbCard);
    [card.firstName, card.lastName] = name.split(" ");
    card.displayName = name;
    card.primaryEmail = `${card.firstName.toLowerCase()}@example.com`;
    MailServices.ab.directories[0].addCard(card);
  }
}

async function addEvents() {
  const calendar = cal.manager.getCalendars()[0];
  calendar.setProperty("disabled", false);

  for (const { title, day, hour, length } of EVENTS) {
    const start = cal.dtz.now();
    start.day += day;
    start.hour = hour;
    start.minute = 0;
    start.second = 0;
    const end = start.clone();
    end.hour += length;

    const event = new CalEvent();
    event.title = title;
    event.startDate = start;
    event.endDate = end;
    await calendar.addItem(event);
  }
}

async function showInbox(inbox) {
  const tabmail = document.getElementById("tabmail");
  while (!tabmail.currentAbout3Pane?.folderTree) {
    await sleep(500);
  }

  const page = tabmail.currentAbout3Pane;
  page.restoreState({ folderPaneVisible: true, messagePaneVisible: true, folderURI: inbox.URI });
  page.document.getElementById("folderPaneHeaderBar").hidden = false;
  page.document.getElementById("folderPaneWriteMessage").disabled = false;
  await sleep(2500);

  page.threadTree.selectedIndex = 1;
  page.threadTree.table.body.focus();
  await sleep(2000);
}

const root = createAccount();
await createFolders(root);
const inbox = root.getChildNamed("Inbox").QueryInterface(Ci.nsIMsgLocalMailFolder);
addMails(inbox);
addContacts();
await addEvents();
await showInbox(inbox);
