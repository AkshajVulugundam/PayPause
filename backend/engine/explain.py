"""Plain-language explanations in English and Hindi."""
from backend.core.security import mask_vpa
from backend.engine.types import Signal

# code: (English title, English detail, Hindi title, Hindi detail)
SIGNALS = {
    "REP_BLOCKLISTED": ("Blocked payee", "The simulated payment provider has blocked this UPI ID.",
                        "ब्लॉक किया गया प्राप्तकर्ता", "नकली (सिम्युलेटेड) भुगतान प्रदाता ने इस UPI ID को ब्लॉक किया है।"),
    "REP_CONFIRMED_REPORTS": ("Confirmed fraud reports", "Reviewers confirmed {count} fraud report(s) against this UPI ID.",
                              "पुष्ट धोखाधड़ी रिपोर्ट", "इस UPI ID के विरुद्ध {count} धोखाधड़ी रिपोर्ट की पुष्टि हुई है।"),
    "REP_PENDING_REPORTS": ("Reported by others", "{count} report(s) about this UPI ID are waiting for review.",
                            "दूसरों ने रिपोर्ट किया", "इस UPI ID पर {count} रिपोर्ट की जाँच बाकी है।"),
    "RULE_COLLECT_REQUEST": ("This takes money from you", "This is a collect request. Approving it SENDS money. You never need a PIN to receive money.",
                             "इससे आपका पैसा कटेगा", "यह कलेक्ट रिक्वेस्ट है। इसे स्वीकार करने पर पैसा जाएगा। पैसा पाने के लिए PIN की ज़रूरत नहीं होती।"),
    "RULE_UNKNOWN_CALLER": ("On a call with an unknown person", "Scammers often stay on the phone and rush you while you pay.",
                            "अनजान व्यक्ति से कॉल जारी", "ठग अक्सर फ़ोन पर बने रहकर जल्दी भुगतान करवाते हैं।"),
    "RULE_ON_CALL": ("Paying someone new during a call", "Pause and finish the call before paying.",
                     "कॉल के दौरान नए व्यक्ति को भुगतान", "भुगतान से पहले रुकें और कॉल समाप्त करें।"),
    "RULE_SCREEN_SHARING": ("Your screen is being shared", "Someone may see your PIN and control what you do.",
                            "आपकी स्क्रीन साझा हो रही है", "कोई आपका PIN देख सकता है और आपसे मनचाहा करवा सकता है।"),
    "RULE_IMPERSONATING_NAME": ("Official-sounding name, unverified ID", "The name suggests an authority or bank, but this ID is not verified.",
                                "सरकारी या बैंक जैसा नाम, ID असत्यापित", "नाम किसी विभाग या बैंक जैसा है, पर यह ID सत्यापित नहीं है।"),
    "RULE_LARGE_NO_HISTORY": ("Large first payment", "This is a large amount and there is no earlier payment to compare with.",
                              "पहला ही भुगतान बहुत बड़ा", "राशि बड़ी है और तुलना के लिए पहले का कोई भुगतान नहीं है।"),
    "LOOKALIKE_PAYEE": ("Looks like another UPI ID", "This ID closely resembles {similar_to}, but it is not the same.",
                        "किसी दूसरी UPI ID की नकल जैसा", "यह ID {similar_to} से बहुत मिलती है, पर वही नहीं है।"),
    "LOOKALIKE_BAIT_NAME": ("Suspicious word in the ID", "The ID contains “{word}”, a word often used to look official.",
                            "ID में संदिग्ध शब्द", "ID में “{word}” शब्द है, जो अक्सर असली दिखने के लिए लगाया जाता है।"),
    "NLP_CREDENTIAL_REQUEST": ("Message asks for OTP, PIN or password", "Genuine banks never ask for these.",
                               "संदेश OTP, PIN या पासवर्ड माँगता है", "असली बैंक ये कभी नहीं माँगते।"),
    "NLP_PAY_TO_RECEIVE": ("Says you must pay or enter a PIN to receive money", "This is false. Receiving money needs no PIN.",
                           "पैसा पाने के लिए PIN या भुगतान माँगा", "यह झूठ है। पैसा पाने के लिए PIN नहीं लगता।"),
    "NLP_THREAT": ("Message uses threats", "Threats of arrest or blocked accounts are a common pressure tactic.",
                   "संदेश में धमकी", "गिरफ़्तारी या खाता बंद होने की धमकी दबाव बनाने का आम तरीका है।"),
    "NLP_AUTHORITY": ("Claims to be an authority", "Check through an official number you find yourself.",
                      "अधिकारी होने का दावा", "खुद खोजे गए आधिकारिक नंबर से जाँच करें।"),
    "NLP_URGENCY": ("Pushes you to hurry", "Scams rely on you not having time to think.",
                    "जल्दी करने का दबाव", "ठगी तभी चलती है जब आपको सोचने का समय न मिले।"),
    "NLP_PRIZE": ("Promises a prize, refund or cashback", "Unexpected money offers are a common bait.",
                  "इनाम, रिफंड या कैशबैक का वादा", "अचानक पैसे का लालच आम जाल है।"),
    "NLP_REMOTE_ACCESS": ("Asks you to install an app or share your screen", "This can give a stranger control of your phone.",
                          "ऐप इंस्टॉल या स्क्रीन साझा करने को कहा", "इससे अनजान व्यक्ति आपका फ़ोन नियंत्रित कर सकता है।"),
    "NLP_KYC": ("KYC update pressure", "Update KYC only inside your bank's own app or branch.",
                "KYC अपडेट का दबाव", "KYC केवल अपने बैंक की ऐप या शाखा में अपडेट करें।"),
    "NLP_SECRECY": ("Asks you to keep it secret", "No genuine official asks you to hide a payment from family.",
                    "बात छिपाने को कहा", "कोई असली अधिकारी परिवार से भुगतान छिपाने को नहीं कहता।"),
    "NLP_INVESTMENT_JOB": ("Easy money or job fee offer", "Guaranteed returns and job fees are warning signs.",
                           "आसान कमाई या नौकरी शुल्क", "पक्के मुनाफ़े का वादा और नौकरी के लिए शुल्क खतरे के संकेत हैं।"),
    "NLP_LINK": ("Message contains a link", "Do not open links from unknown senders.",
                 "संदेश में लिंक", "अनजान भेजने वाले के लिंक न खोलें।"),
    "BEH_AMOUNT_SPIKE": ("Much larger than usual", "About {ratio}× your usual payment.",
                         "सामान्य से बहुत बड़ी राशि", "आपके सामान्य भुगतान से लगभग {ratio} गुना।"),
    "BEH_NEW_PAYEE": ("First payment to this ID", "You have not paid this ID before.",
                      "इस ID को पहला भुगतान", "आपने इस ID को पहले भुगतान नहीं किया है।"),
    "BEH_ODD_HOUR": ("Unusual time", "You do not usually pay at this hour.",
                     "असामान्य समय", "आप आम तौर पर इस समय भुगतान नहीं करते।"),
    "BEH_VELOCITY": ("Many payments in a short time", "{count} payments completed in the last hour.",
                     "कम समय में कई भुगतान", "पिछले एक घंटे में {count} भुगतान हुए।"),
    "BEH_NEW_DEVICE": ("New device", "This payment comes from a device not used before.",
                       "नया डिवाइस", "यह भुगतान ऐसे डिवाइस से है जो पहले इस्तेमाल नहीं हुआ।"),
    "ML_PATTERN": ("Pattern resembles fraud examples", "The model, trained on synthetic data only, rates this combination as risky.",
                   "धोखाधड़ी के उदाहरणों जैसा पैटर्न", "केवल बनावटी डेटा पर प्रशिक्षित मॉडल इसे जोखिम भरा मानता है।"),
}

PLAYBOOK_TEXT = {
    "DIGITAL_ARREST": ("“Digital arrest” scam", "Police and courts do not arrest people over video calls or ask for money to clear a case.",
                       "“डिजिटल अरेस्ट” ठगी", "पुलिस या अदालत वीडियो कॉल पर गिरफ़्तार नहीं करती और केस हटाने के लिए पैसे नहीं माँगती।"),
    "REMOTE_ACCESS": ("Remote access scam", "The caller tries to watch or control your phone.",
                      "रिमोट एक्सेस ठगी", "कॉल करने वाला आपका फ़ोन देखने या चलाने की कोशिश करता है।"),
    "REFUND_COLLECT": ("Fake refund / collect request", "A request disguised as money coming to you.",
                       "नकली रिफंड / कलेक्ट रिक्वेस्ट", "पैसा आने के बहाने पैसा माँगा जाता है।"),
    "KYC_SUSPENSION": ("KYC suspension scam", "Fear of a blocked account is used to get money or codes.",
                       "KYC बंद होने वाली ठगी", "खाता बंद होने का डर दिखाकर पैसे या कोड लिए जाते हैं।"),
    "LOOKALIKE_PAYEE": ("Lookalike payee", "An ID made to look like one you trust.",
                        "नकली मिलती-जुलती ID", "आपकी भरोसेमंद ID जैसी दिखने वाली ID।"),
    "PRIZE_ADVANCE_FEE": ("Prize or refund bait", "You are asked to pay to get a reward.",
                          "इनाम का जाल", "इनाम पाने के लिए पहले पैसे माँगे जाते हैं।"),
    "INVESTMENT_JOB": ("Investment or job scam", "Money is taken upfront against promised earnings.",
                       "निवेश या नौकरी ठगी", "कमाई के वादे पर पहले पैसे लिए जाते हैं।"),
    "IMPERSONATION": ("Impersonation", "Someone may be pretending to be an official or a company.",
                      "नकली पहचान", "कोई खुद को अधिकारी या कंपनी बता रहा हो सकता है।"),
    "ACCOUNT_TAKEOVER": ("Possible account takeover", "The activity does not look like your normal use.",
                         "खाते पर कब्ज़े की आशंका", "गतिविधि आपके सामान्य इस्तेमाल जैसी नहीं है।"),
    "UNKNOWN_COLLECT": ("Unexpected collect request", "Decline requests you did not expect.",
                        "अचानक आई कलेक्ट रिक्वेस्ट", "जिस रिक्वेस्ट की उम्मीद न हो, उसे अस्वीकार करें।"),
}

ACTIONS = {
    "PROCEED_NORMAL": ("Check the name and amount, then pay.", "नाम और राशि जाँचें, फिर भुगतान करें।"),
    "VERIFY_PAYEE": ("Confirm the UPI ID with the person through a number you already know.", "पहले से पता नंबर पर संपर्क करके UPI ID की पुष्टि करें।"),
    "END_CALL": ("End the call and stop screen sharing.", "कॉल काटें और स्क्रीन साझा करना बंद करें।"),
    "DECLINE_COLLECT": ("Decline the collect request.", "कलेक्ट रिक्वेस्ट अस्वीकार करें।"),
    "NEVER_SHARE": ("Never share your OTP, PIN or password.", "OTP, PIN या पासवर्ड कभी न बताएँ।"),
    "DO_NOT_PAY": ("Do not pay. Cancel this payment.", "भुगतान न करें। इसे रद्द करें।"),
    "REPORT": ("Report it: call 1930 or visit cybercrime.gov.in.", "रिपोर्ट करें: 1930 पर कॉल करें या cybercrime.gov.in पर जाएँ।"),
}

SUMMARY = {
    "GREEN": ("No strong warning signs found. This is not a guarantee of safety.",
              "कोई बड़ा खतरे का संकेत नहीं मिला। यह सुरक्षा की गारंटी नहीं है।"),
    "AMBER": ("Pause. Some things about this payment are unusual. Check before you pay.",
              "रुकें। इस भुगतान में कुछ बातें असामान्य हैं। पहले जाँचें।"),
    "RED": ("Stop. This payment shows strong signs of fraud.",
            "रुकिए। इस भुगतान में धोखाधड़ी के गंभीर संकेत हैं।"),
}


def _pick(pair_start: int, row: tuple, lang: str) -> str:
    return row[pair_start + (2 if lang == "hi" else 0)]


def render_signal(signal: Signal, lang: str) -> dict:
    row = SIGNALS[signal.code]
    params = dict(signal.params)
    if "similar_to" in params:  # may be another person's ID: mask it
        params["similar_to"] = mask_vpa(params["similar_to"])
    severity = "high" if signal.points >= 45 else "medium" if signal.points >= 20 else "low"
    return {"code": signal.code, "category": signal.source, "severity": severity,
            "points": signal.points, "title": _pick(0, row, lang),
            "detail": _pick(1, row, lang).format(**params)}


def actions_for(level: str, codes: set[str]) -> list[str]:
    if level == "GREEN":
        return ["PROCEED_NORMAL"]
    actions = []
    if level == "RED":
        actions.append("DO_NOT_PAY")
    if codes & {"RULE_UNKNOWN_CALLER", "RULE_ON_CALL", "RULE_SCREEN_SHARING", "NLP_REMOTE_ACCESS"}:
        actions.append("END_CALL")
    if "RULE_COLLECT_REQUEST" in codes:
        actions.append("DECLINE_COLLECT")
    actions.append("VERIFY_PAYEE")
    if codes & {"NLP_CREDENTIAL_REQUEST", "NLP_KYC", "NLP_REMOTE_ACCESS"}:
        actions.append("NEVER_SHARE")
    if level == "RED":
        actions.append("REPORT")
    return actions


def render(level: str, signals: list[Signal], playbook_id: str | None, lang: str) -> dict:
    index = 1 if lang == "hi" else 0
    playbook = None
    if playbook_id:
        row = PLAYBOOK_TEXT[playbook_id]
        playbook = {"id": playbook_id, "name": _pick(0, row, lang), "description": _pick(1, row, lang)}
    ordered = sorted(signals, key=lambda s: -s.points)
    return {
        "explanation": SUMMARY[level][index],
        "signals": [render_signal(s, lang) for s in ordered],
        "recommended_actions": [ACTIONS[a][index]
                                for a in actions_for(level, {s.code for s in signals})],
        "playbook": playbook,
    }
