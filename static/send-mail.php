<?php
/*
 * Form handler for all mail forms on the site:
 *   contact.html (form=contact), join.html (form=join, or form=join_new_project: the version
 *   chosen in content/join.md),
 *   contributors.html (form=sponsor: the old name of the form, kept, nobody sees it)
 *
 * 1. Sends the entries to the team mailbox (Reply-To = the visitor).
 * 2. Sends the visitor a short confirmation mail with a fixed text
 *    (none of their entries, so the form can't be misused to send spam to others).
 * 3. Answers with JSON when the page sends the form in the background (fetch);
 *    without JavaScript it redirects to email-sent.html or back to the form.
 *
 * PHPMailer sends the mails through the mail server named in mail-config.php. That file is
 * best kept outside the web folder (it is looked for here and up to two folders above).
 *
 * The labels below are the ones on the pages: they appear in the error messages
 * ("Last name is missing") and in the mail to the team. tools/check.py compares the
 * field names and the page of each form with the built pages.
 */

use PHPMailer\PHPMailer\Exception;
use PHPMailer\PHPMailer\PHPMailer;

require __DIR__ . '/lib/PHPMailer/Exception.php';
require __DIR__ . '/lib/PHPMailer/PHPMailer.php';
require __DIR__ . '/lib/PHPMailer/SMTP.php';

const RATE_LIMIT   = 10;        // messages per visitor ...
const RATE_WINDOW  = 3600;     // ... per hour
const MAX_UPLOAD   = 10485760; // 10 MB
const UPLOAD_TYPES = ['pdf', 'doc', 'docx', 'odt', 'txt', 'jpg', 'jpeg', 'png'];
const SENT_PAGE    = 'email-sent.html';

/*
 * Fields per form: name => [label, max length, required, type]
 * type: line (single line), text (multi-line), email, url, choice (one of $CHOICES)
 */
/* The choices of the dropdowns. content/join.md lists the same (tools/check.py compares them). */
$CHOICES = [
    'degree'         => ["Bachelor's", "Master's"],
    'team_primary'   => ['Lab', 'Dry lab', 'Human Practices', 'Funding'],
    'team_secondary' => ['Lab', 'Dry lab', 'Human Practices', 'Wiki and website', 'Design', 'Funding', 'Social media (videography, editing)'],
];

$FORMS = [
    'contact' => [
        'page'    => 'contact.html',
        'kind'    => 'message',
        'subject' => function ($v) { return '[Website] ' . $v['subject']; },
        'name'    => function ($v) { return $v['name']; },
        'upload'  => false,
        'fields'  => [
            'name'    => ['Name', 100, true, 'line'],
            'email'   => ['E-mail', 254, true, 'email'],
            'subject' => ['Subject', 150, true, 'line'],
            'message' => ['Message', 5000, true, 'text'],
        ],
    ],
    'join' => [                     // content/apply/ongoing-project.yml: joining the running project
        'page'    => 'join.html',
        'kind'    => 'application',
        'subject' => function ($v) { return '[Application] ' . $v['first_name'] . ' ' . $v['last_name'] . ' (' . $v['major_term'] . ')'; },
        'name'    => function ($v) { return $v['first_name'] . ' ' . $v['last_name']; },
        'upload'  => true,
        'fields'  => [
            'first_name' => ['First name', 60, true, 'line'],
            'last_name'  => ['Last name', 60, true, 'line'],
            'major_term' => ['Study programme and semester', 100, true, 'line'],
            'email'      => ['E-mail', 254, true, 'email'],
            'message'    => ['Why do you want to join?', 5000, true, 'text'],
        ],
    ],
    'join_new_project' => [         // content/apply/new-project.yml: a new team for a new project
        'page'    => 'join.html',
        'kind'    => 'application',
        'subject' => function ($v) { return '[Application] ' . $v['first_name'] . ' ' . $v['last_name'] . ', ' . $v['team_primary'] . ' (' . $v['major_term'] . ')'; },
        'name'    => function ($v) { return $v['first_name'] . ' ' . $v['last_name']; },
        'upload'  => true,
        'fields'  => [
            'first_name'     => ['First name', 60, true, 'line'],
            'last_name'      => ['Last name', 60, true, 'line'],
            'email'          => ['E-mail', 254, true, 'email'],
            'degree'         => ['Degree', 40, true, 'choice'],
            'major_term'     => ['Study programme and semester', 100, true, 'line'],
            'team_primary'   => ['Primary team', 60, true, 'choice'],
            'team_secondary' => ['Secondary team', 60, false, 'choice'],
            'message'        => ['What motivates you to join the team?', 1000, true, 'text'],
            'project_idea'   => ['Your project idea', 400, true, 'text'],
            'additional'     => ['Anything else you want to tell us?', 4000, false, 'text'],
        ],
    ],
    'sponsor' => [
        'page'    => 'contributors.html',
        'kind'    => 'request to become a contributor',
        'subject' => function ($v) { return '[Contributor] ' . $v['company'] . ' (' . $v['first_name'] . ' ' . $v['last_name'] . ')'; },
        'name'    => function ($v) { return $v['first_name'] . ' ' . $v['last_name']; },
        'upload'  => true,
        'fields'  => [
            'first_name' => ['First name', 60, true, 'line'],
            'last_name'  => ['Last name', 60, true, 'line'],
            'company'    => ['Company or organisation', 150, true, 'line'],
            'phone'      => ['Phone', 40, false, 'line'],
            'email'      => ['E-mail', 254, true, 'email'],
            'website'    => ['Website', 200, false, 'url'],
            'message'    => ['How would you like to support us?', 5000, true, 'text'],
        ],
    ],
];

$wantsJson = isset($_SERVER['HTTP_ACCEPT']) && strpos($_SERVER['HTTP_ACCEPT'], 'application/json') !== false;
$returnPage = 'contact.html';

/* $detail is only shown on the page when 'debug' => true in mail-config.php */
function respond($ok, $message, $status = 200, $detail = '')
{
    global $wantsJson, $returnPage;
    if ($wantsJson) {
        http_response_code($status);
        header('Content-Type: application/json; charset=utf-8');
        $body = ['ok' => $ok, 'message' => $message];
        if ($ok) {
            $body['redirect'] = SENT_PAGE;
        }
        if ($detail !== '') {
            $body['detail'] = $detail;
        }
        echo json_encode($body);
    } else {
        header('Location: ' . ($ok ? SENT_PAGE : $returnPage . '#formError'), true, 303);
    }
    exit;
}

/* Remove line breaks so a value can never add extra email headers */
function oneLine($value)
{
    return trim(preg_replace('/[\r\n\t]+/', ' ', $value));
}

function textLength($value)
{
    return function_exists('mb_strlen') ? mb_strlen($value, 'UTF-8') : strlen($value);
}

function bytesFromIni($value)
{
    $value = trim((string) $value);
    $number = (int) $value;
    switch (strtolower(substr($value, -1))) {
        case 'g': return $number * 1073741824;
        case 'm': return $number * 1048576;
        case 'k': return $number * 1024;
    }
    return $number;
}

/* Our 10 MB limit, or less if the server's PHP settings allow less */
function uploadLimit()
{
    $limits = [MAX_UPLOAD, bytesFromIni(ini_get('upload_max_filesize')), bytesFromIni(ini_get('post_max_size'))];
    return min(array_filter($limits));
}

function megabytes($bytes)
{
    return rtrim(rtrim(number_format($bytes / 1048576, 1), '0'), '.') . ' MB';
}

/* The files that count a visitor's messages (see rateLimited) */
function countFile($name)
{
    return rtrim(sys_get_temp_dir(), '/') . '/synbio-contact-' . $name;
}

/* Delete the count files whose last message is more than an hour old (privacy policy, section 6).
   Runs whenever this script is called, so also for bots and incomplete forms. */
function deleteOldCounts()
{
    foreach (glob(countFile('*')) ?: [] as $file) {
        $time = @filemtime($file);
        if ($time !== false && $time <= time() - RATE_WINDOW) {
            @unlink($file);
        }
    }
}

/* Simple limit per visitor. Only a hash of the IP address is stored, for one hour. */
function rateLimited()
{
    $ip = isset($_SERVER['REMOTE_ADDR']) ? $_SERVER['REMOTE_ADDR'] : 'unknown';
    $file = countFile(hash('sha256', $ip . __FILE__));
    $now = time();
    $times = [];
    if (is_file($file)) {
        $times = array_filter(array_map('intval', explode(',', (string) file_get_contents($file))), function ($t) use ($now) {
            return $t > $now - RATE_WINDOW;
        });
    }
    if (count($times) >= RATE_LIMIT) {
        return true;
    }
    $times[] = $now;
    file_put_contents($file, implode(',', $times), LOCK_EX);
    return false;
}

function newMailer($config)
{
    $mail = new PHPMailer(true);
    $mail->isSMTP();
    $mail->Host       = $config['smtp_host'];
    $mail->Port       = (int) $config['smtp_port'];
    $mail->SMTPAuth   = true;
    $mail->Username   = $config['smtp_username'];
    $mail->Password   = $config['smtp_password'];
    $mail->SMTPSecure = $mail->Port === 465 ? PHPMailer::ENCRYPTION_SMTPS : PHPMailer::ENCRYPTION_STARTTLS;
    $mail->CharSet    = PHPMailer::CHARSET_UTF8;
    $mail->setFrom($config['from_address'], $config['from_name']);
    $mail->isHTML(false);
    return $mail;
}

deleteOldCounts();

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Allow: POST');
    respond(false, 'Please use one of the forms on our website.', 405);
}

// Upload bigger than post_max_size: PHP drops the whole request, so $_POST is empty
if (empty($_POST) && isset($_SERVER['CONTENT_LENGTH']) && (int) $_SERVER['CONTENT_LENGTH'] > 0) {
    respond(false, 'Your file is too large. Please upload a file of at most ' . megabytes(uploadLimit()) . '.', 413);
}

$formId = isset($_POST['form']) ? (string) $_POST['form'] : 'contact';
if (!isset($FORMS[$formId])) {
    respond(false, 'Unknown form.', 400);
}
$form = $FORMS[$formId];
$returnPage = $form['page'];

// Hidden "website_url" field: people never see it, spam bots fill it in. Pretend it worked.
if (!empty($_POST['website_url'])) {
    respond(true, 'Thank you! Your message has been sent.');
}

/* ---------- Check the entries ---------- */
$values = [];
foreach ($form['fields'] as $key => $field) {
    list($label, $max, $required, $type) = $field;
    $raw = isset($_POST[$key]) ? (string) $_POST[$key] : '';
    $value = $type === 'text' ? trim(str_replace("\r\n", "\n", $raw)) : oneLine($raw);

    if ($value === '') {
        if ($required) {
            respond(false, 'Please fill in all required fields (' . $label . ' is missing).', 422);
        }
        $values[$key] = '';
        continue;
    }
    if (textLength($value) > $max) {
        respond(false, $label . ' is too long. Please shorten it and try again.', 422);
    }
    switch ($type) {
        case 'choice':
            if (!in_array($value, $CHOICES[$key], true)) {
                respond(false, 'Please choose one of the options for ' . $label . '.', 422);
            }
            break;
        case 'email':
            if (!PHPMailer::validateAddress($value)) {
                respond(false, 'Please enter a valid e-mail address.', 422);
            }
            break;
        case 'url':
            if (!preg_match('~^https?://~i', $value)) {
                $value = 'https://' . $value;
            }
            if (!filter_var($value, FILTER_VALIDATE_URL)) {
                respond(false, 'Please enter a valid website address.', 422);
            }
            break;
    }
    $values[$key] = $value;
}

/* ---------- Optional file ---------- */
$upload = null;
if ($form['upload'] && isset($_FILES['attachment']) && $_FILES['attachment']['error'] !== UPLOAD_ERR_NO_FILE) {
    $file = $_FILES['attachment'];
    if ($file['error'] === UPLOAD_ERR_INI_SIZE || $file['error'] === UPLOAD_ERR_FORM_SIZE || $file['size'] > uploadLimit()) {
        respond(false, 'Your file is too large. Please upload a file of at most ' . megabytes(uploadLimit()) . '.', 413);
    }
    if ($file['error'] !== UPLOAD_ERR_OK || !is_uploaded_file($file['tmp_name'])) {
        respond(false, 'The file could not be uploaded. Please try again.', 400);
    }
    $extension = strtolower(pathinfo($file['name'], PATHINFO_EXTENSION));
    if (!in_array($extension, UPLOAD_TYPES, true)) {
        respond(false, 'Please upload a PDF, Word, OpenDocument, text, JPG or PNG file.', 415);
    }
    // Keep a safe file name: letters, digits, dot, dash, underscore
    $safeName = trim(preg_replace('/[^A-Za-z0-9._-]+/', '_', pathinfo($file['name'], PATHINFO_FILENAME)), '._');
    $upload = ['path' => $file['tmp_name'], 'name' => ($safeName !== '' ? $safeName : 'attachment') . '.' . $extension];
}

if (rateLimited()) {
    respond(false, 'You have sent several messages already. Please try again later or email us directly.', 429);
}

/* mail-config.php: next to this file, or up to two folders above it. Outside the web
   folder (in the home folder, above html/) it can never be downloaded, and the
   upload, which replaces the web folder, never touches it. */
$configFile = null;
for ($dir = __DIR__, $up = 0; $up <= 2; $dir = dirname($dir), $up++) {
    if (@is_file($dir . '/mail-config.php')) {   // @: outside PHP's open_basedir it is simply not found
        $configFile = $dir . '/mail-config.php';
        break;
    }
}
if ($configFile === null || !is_readable($configFile)) {
    error_log('Mail form: mail-config.php is missing or not readable');
    respond(false, 'Sorry, the message could not be sent. Please email us directly.', 500,
        $configFile === null ? 'mail-config.php was not found next to send-mail.php or up to two folders above it.'
                             : 'mail-config.php was found but PHP may not read it (file permissions).');
}
$config = require $configFile;
$debug = !empty($config['debug']);

$visitorName = call_user_func($form['name'], $values);

/* ---------- 1. Mail to the team ---------- */
$line = str_repeat('-', 56) . "\n";
$body = $line;
$long = '';
foreach ($form['fields'] as $key => $field) {
    if ($field[3] === 'text') {
        $long .= "\n" . $field[0] . "\n" . $values[$key] . "\n";
    } else {
        $body .= str_pad($field[0] . ':', 24) . ($values[$key] !== '' ? $values[$key] : '-') . "\n";
    }
}
if ($upload) {
    $body .= str_pad('Attached file:', 24) . $upload['name'] . "\n";
}
$body .= $line . $long;

$mail = null;
try {
    $mail = newMailer($config);
    $mail->addAddress($config['to_address'], $config['to_name']);
    $mail->addReplyTo($values['email'], $visitorName); // "Reply" in the mail program answers the visitor
    $mail->Subject = call_user_func($form['subject'], $values);
    $mail->Body = $body;
    if ($upload) {
        $mail->addAttachment($upload['path'], $upload['name']);
    }
    $mail->send();
} catch (Exception $e) {
    $reason = $mail ? $mail->ErrorInfo : $e->getMessage();
    error_log('Mail form: ' . $reason);
    respond(false, 'Sorry, the message could not be sent. Please try again later or email us directly.', 500,
        $debug ? 'SMTP error: ' . $reason : '');
}

/* ---------- 2. Confirmation to the visitor (fixed text only) ---------- */
$confirm = null;
try {
    $confirm = newMailer($config);
    $confirm->addAddress($values['email']);
    $confirm->addReplyTo($config['to_address'], $config['to_name']);
    $confirm->Subject = 'We received your ' . $form['kind'] . ' - SynBio Team Stuttgart';
    $confirm->Body = "Hello,\n\n"
        . 'thank you for contacting the SynBio Team of the University of Stuttgart. '
        . 'We have received your ' . $form['kind'] . " and will get back to you as soon as possible.\n\n"
        . "If you did not fill out a form on our website, you can simply ignore this e-mail.\n\n"
        . "Best regards\n"
        . "SynBio Team University of Stuttgart\n"
        . $config['to_address'] . "\n";
    $confirm->send();
} catch (Exception $e) {
    // The team already has the message, so the visitor still gets the success page
    error_log('Mail form confirmation: ' . ($confirm ? $confirm->ErrorInfo : $e->getMessage()));
}

respond(true, 'Thank you! Your message has been sent.');
