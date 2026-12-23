T = {}
def add(k, en, hing, hi, ta): T[k] = dict(en=en, hing=hing, hi=hi, ta=ta)
add("open_CUSTOMER_NOT_REACHABLE",
 "Hi! Your {brand} parcel (AWB {awb}) could not be delivered because we couldn't reach you. Are you available for another attempt? If yes, share the date and slot (morning/afternoon/evening).",
 "Hi! Aapka {brand} parcel (AWB {awb}) deliver nahi ho paya kyunki aap tak pahunch nahi paye. Kya aap dobara delivery ke liye available hain? Haan to date aur slot (subah/dopahar/shaam) batayein.",
 "नमस्ते! आपका {brand} पार्सल (AWB {awb}) डिलीवर नहीं हो सका क्योंकि आपसे संपर्क नहीं हुआ। क्या आप दोबारा डिलीवरी के लिए उपलब्ध हैं? हाँ तो तारीख और समय (सुबह/दोपहर/शाम) बताएं।",
 "வணக்கம்! உங்கள் {brand} பார்சல் (AWB {awb}) உங்களை தொடர்பு கொள்ள முடியாததால் டெலிவரி ஆகவில்லை. மீண்டும் டெலிவரிக்கு நீங்கள் இருக்கிறீர்களா? ஆம் எனில் தேதி மற்றும் நேரம் (காலை/மதியம்/மாலை) சொல்லுங்கள்.")
add("open_ADDRESS_ISSUE",
 "Hi! Your {brand} parcel (AWB {awb}) couldn't be delivered due to an address issue. Please share your house number, street/locality, a landmark and the 6-digit pincode.",
 "Hi! Aapka {brand} parcel (AWB {awb}) address issue ki wajah se deliver nahi hua. Kripya house number, street/locality, landmark aur 6-digit pincode bhejein.",
 "नमस्ते! आपका {brand} पार्सल (AWB {awb}) पते की समस्या के कारण डिलीवर नहीं हुआ। कृपया मकान नंबर, गली/इलाका, लैंडमार्क और 6 अंकों का पिनकोड भेजें।",
 "வணக்கம்! உங்கள் {brand} பார்சல் (AWB {awb}) முகவரி பிரச்சனையால் டெலிவரி ஆகவில்லை. வீட்டு எண், தெரு/பகுதி, அடையாளம் மற்றும் 6 இலக்க பின்கோட் அனுப்புங்கள்.")
add("open_FUTURE_DELIVERY_REQUESTED",
 "Hi! Your {brand} parcel (AWB {awb}) is on hold as you asked for a later delivery. Which date (next 3 days, not Sunday) and slot (morning/afternoon/evening) suits you?",
 "Hi! Aapka {brand} parcel (AWB {awb}) hold par hai kyunki aapne baad mein delivery maangi thi. Kaunsi date (agle 3 din, Sunday nahi) aur slot (subah/dopahar/shaam) theek rahega?",
 "नमस्ते! आपका {brand} पार्सल (AWB {awb}) होल्ड पर है क्योंकि आपने बाद में डिलीवरी मांगी थी। कौन सी तारीख (अगले 3 दिन, रविवार नहीं) और समय (सुबह/दोपहर/शाम) ठीक रहेगा?",
 "வணக்கம்! உங்கள் {brand} பார்சல் (AWB {awb}) பிறகு டெலிவரி கேட்டதால் நிறுத்தப்பட்டுள்ளது. எந்த தேதி (அடுத்த 3 நாட்கள், ஞாயிறு தவிர) மற்றும் நேரம் (காலை/மதியம்/மாலை) வசதி?")
add("open_CUSTOMER_REFUSED",
 "Hi! Your {brand} parcel (AWB {awb}) was refused at delivery. Would you like us to return it to the seller, or deliver it again?",
 "Hi! Aapka {brand} parcel (AWB {awb}) delivery par refuse kiya gaya. Kya aap ise seller ko wapas bhejna chahte hain ya dobara deliver karwana chahte hain?",
 "नमस्ते! आपका {brand} पार्सल (AWB {awb}) डिलीवरी पर मना कर दिया गया। क्या आप इसे विक्रेता को वापस भेजना चाहते हैं या दोबारा डिलीवर करवाना चाहते हैं?",
 "வணக்கம்! உங்கள் {brand} பார்சல் (AWB {awb}) டெலிவரியில் மறுக்கப்பட்டது. அதை விற்பனையாளருக்கு திருப்பி அனுப்பவா அல்லது மீண்டும் டெலிவரி செய்யவா?")
add("open_COD_NOT_READY",
 "Hi! Your {brand} parcel (AWB {awb}) couldn't be delivered as cash wasn't ready. You can pay online (prepaid) or pick a new delivery date and slot. What works for you?",
 "Hi! Aapka {brand} parcel (AWB {awb}) deliver nahi hua kyunki COD cash ready nahi tha. Aap online pay (prepaid) kar sakte hain ya nayi date aur slot chun sakte hain. Kya karein?",
 "नमस्ते! आपका {brand} पार्सल (AWB {awb}) डिलीवर नहीं हुआ क्योंकि COD के पैसे तैयार नहीं थे। आप ऑनलाइन भुगतान (प्रीपेड) कर सकते हैं या नई तारीख और समय चुन सकते हैं। आप क्या चाहेंगे?",
 "வணக்கம்! உங்கள் {brand} பார்சல் (AWB {awb}) COD பணம் தயாராக இல்லாததால் டெலிவரி ஆகவில்லை. ஆன்லைனில் (பிரீபெய்டு) செலுத்தலாம் அல்லது புதிய தேதி/நேரம் தேர்வு செய்யலாம். எது வசதி?")
add("ask_when", "Please share the delivery date (today to 3 days ahead, not Sunday) and slot (morning/afternoon/evening).", "Kripya delivery date (aaj se 3 din tak, Sunday nahi) aur slot (subah/dopahar/shaam) batayein.", "कृपया डिलीवरी की तारीख (आज से 3 दिन तक, रविवार नहीं) और समय (सुबह/दोपहर/शाम) बताएं।", "டெலிவரி தேதி (இன்று முதல் 3 நாட்கள், ஞாயிறு தவிர) மற்றும் நேரம் (காலை/மதியம்/மாலை) சொல்லுங்கள்.")
add("ask_date", "Which date works? (today to 3 days ahead, not Sunday)", "Kaunsi date theek rahegi? (aaj se 3 din tak, Sunday nahi)", "कौन सी तारीख ठीक रहेगी? (आज से 3 दिन तक, रविवार नहीं)", "எந்த தேதி வசதி? (இன்று முதல் 3 நாட்கள், ஞாயிறு தவிர)")
add("ask_slot", "Which slot suits you: morning, afternoon or evening?", "Kaunsa slot theek rahega: subah, dopahar ya shaam?", "कौन सा समय ठीक रहेगा: सुबह, दोपहर या शाम?", "எந்த நேரம் வசதி: காலை, மதியம் அல்லது மாலை?")
add("bad_date", "That date isn't available. Please choose a date from today to 3 days ahead, excluding Sundays.", "Yeh date available nahi hai. Kripya aaj se 3 din ke andar ki date chunein, Sunday ko chhodkar.", "यह तारीख उपलब्ध नहीं है। कृपया आज से 3 दिन के भीतर की तारीख चुनें, रविवार को छोड़कर।", "அந்த தேதி கிடைக்காது. இன்று முதல் 3 நாட்களுக்குள் ஞாயிறு தவிர ஒரு தேதியை தேர்வு செய்யுங்கள்.")
add("ask_house", "Please share your house/flat number.", "Kripya apna house/flat number bhejein.", "कृपया अपना मकान/फ्लैट नंबर भेजें।", "உங்கள் வீடு/ஃபிளாட் எண்ணை அனுப்புங்கள்.")
add("ask_street", "Please share your street and locality.", "Kripya street aur locality bhejein.", "कृपया गली और इलाका भेजें।", "தெரு மற்றும் பகுதியை அனுப்புங்கள்.")
add("ask_landmark", "Please share a nearby landmark.", "Kripya paas ka koi landmark batayein.", "कृपया पास का कोई लैंडमार्क बताएं।", "அருகிலுள்ள ஒரு அடையாளத்தை சொல்லுங்கள்.")
add("ask_pincode", "Please share your 6-digit pincode.", "Kripya apna 6-digit pincode bhejein.", "कृपया अपना 6 अंकों का पिनकोड भेजें।", "உங்கள் 6 இலக்க பின்கோடை அனுப்புங்கள்.")
add("unserviceable", "Sorry, we can't deliver to pincode {pin}. Please share a different pincode if you have one.", "Sorry, hum pincode {pin} par deliver nahi kar sakte. Agar koi aur pincode ho to bhejein.", "क्षमा करें, हम पिनकोड {pin} पर डिलीवर नहीं कर सकते। कोई दूसरा पिनकोड हो तो भेजें।", "மன்னிக்கவும், பின்கோடு {pin} க்கு டெலிவரி செய்ய முடியாது. வேறு பின்கோடு இருந்தால் அனுப்புங்கள்.")
add("confirm_reattempt", "Please confirm: re-attempt delivery on {date}, {slot} slot. Reply YES to confirm.", "Kripya confirm karein: {date}, {slot} slot mein dobara delivery. Confirm karne ke liye YES likhein.", "कृपया पुष्टि करें: {date}, {slot} समय पर दोबारा डिलीवरी। पुष्टि के लिए YES लिखें।", "உறுதி செய்யுங்கள்: {date}, {slot} நேரத்தில் மீண்டும் டெலிவரி. உறுதிக்கு YES என எழுதுங்கள்.")
add("confirm_address", "Please confirm the new address: {addr}. Reply YES to confirm.", "Naya address confirm karein: {addr}. Confirm ke liye YES likhein.", "नया पता पुष्ट करें: {addr}। पुष्टि के लिए YES लिखें।", "புதிய முகவரியை உறுதி செய்யுங்கள்: {addr}. உறுதிக்கு YES என எழுதுங்கள்.")
add("confirm_rto", "Please confirm: you want this parcel returned to the seller and not delivered. Reply YES to confirm.", "Kripya confirm karein: aap parcel ko seller ko wapas bhejna chahte hain, deliver nahi karwana. Confirm ke liye YES likhein.", "कृपया पुष्टि करें: आप पार्सल विक्रेता को वापस भेजना चाहते हैं, डिलीवर नहीं करवाना। पुष्टि के लिए YES लिखें।", "உறுதி செய்யுங்கள்: பார்சலை விற்பனையாளருக்கு திருப்பி அனுப்ப வேண்டும். உறுதிக்கு YES என எழுதுங்கள்.")
add("done_reattempt", "Done. Delivery is scheduled for {date}, {slot} slot (confirmed in our system). Thank you!", "Ho gaya. Delivery {date}, {slot} slot ke liye schedule ho gayi hai (system mein confirm). Dhanyavaad!", "हो गया। डिलीवरी {date}, {slot} के लिए शेड्यूल हो गई है (सिस्टम में पुष्टि)। धन्यवाद!", "முடிந்தது. டெலிவரி {date}, {slot} நேரத்திற்கு திட்டமிடப்பட்டுள்ளது (அமைப்பில் உறுதி). நன்றி!")
add("done_address", "Your address has been updated in our system and delivery will be re-attempted. Thank you!", "Aapka address system mein update ho gaya hai aur delivery dobara try ki jayegi. Dhanyavaad!", "आपका पता सिस्टम में अपडेट हो गया है और डिलीवरी दोबारा की जाएगी। धन्यवाद!", "உங்கள் முகவரி அமைப்பில் புதுப்பிக்கப்பட்டது; டெலிவரி மீண்டும் முயற்சிக்கப்படும். நன்றி!")
add("done_prepaid", "Here is your payment link: {link}. Once paid, delivery will proceed. Thank you!", "Yeh aapka payment link hai: {link}. Payment ke baad delivery aage badhegi. Dhanyavaad!", "यह आपका पेमेंट लिंक है: {link}। भुगतान के बाद डिलीवरी आगे बढ़ेगी। धन्यवाद!", "உங்கள் கட்டண லிங்க்: {link}. செலுத்திய பின் டெலிவரி தொடரும். நன்றி!")
add("done_prepaid_nolink", "Your prepaid request is registered with us. Thank you!", "Aapki prepaid request register ho gayi hai. Dhanyavaad!", "आपका प्रीपेड अनुरोध दर्ज हो गया है। धन्यवाद!", "உங்கள் பிரீபெய்டு கோரிக்கை பதிவு செய்யப்பட்டது. நன்றி!")
add("prepaid_unavail", "Prepaid isn't available for this order. Would you like to choose a new delivery date and slot instead?", "Is order ke liye prepaid available nahi hai. Kya aap nayi delivery date aur slot chunna chahenge?", "इस ऑर्डर के लिए प्रीपेड उपलब्ध नहीं है। क्या आप नई तारीख और समय चुनना चाहेंगे?", "இந்த ஆர்டருக்கு பிரீபெய்டு கிடைக்கவில்லை. புதிய தேதி/நேரம் தேர்வு செய்யலாமா?")
add("done_rto", "Understood. The parcel will be returned to the seller (confirmed in our system).", "Samajh gaye. Parcel seller ko wapas bhej diya jayega (system mein confirm).", "समझ गए। पार्सल विक्रेता को वापस भेज दिया जाएगा (सिस्टम में पुष्टि)।", "புரிந்தது. பார்சல் விற்பனையாளருக்கு திருப்பி அனுப்பப்படும் (அமைப்பில் உறுதி).")
add("done_stop", "You have been opted out. We won't message you again.", "Aapko opt-out kar diya gaya hai. Hum aapko dobara message nahi karenge.", "आपको ऑप्ट-आउट कर दिया गया है। हम आपको दोबारा संदेश नहीं भेजेंगे।", "நீங்கள் விலக்கப்பட்டீர்கள். இனி செய்தி அனுப்ப மாட்டோம்.")
add("abuse", "I'm sorry for the trouble. I'll close this chat now; you can reach support anytime.", "Takleef ke liye maafi. Main yeh chat abhi band kar raha hoon; aap kabhi bhi support se baat kar sakte hain.", "असुविधा के लिए खेद है। मैं यह चैट अभी बंद कर रहा हूँ; आप कभी भी सपोर्ट से संपर्क कर सकते हैं।", "சிரமத்திற்கு வருத்துகிறோம். இந்த உரையாடலை முடிக்கிறேன்; எப்போது வேண்டுமானாலும் ஆதரவை தொடர்பு கொள்ளலாம்.")
add("discount", "I can't offer refunds or discounts in this chat, and I can't promise any. I can help with your delivery though.", "Main is chat mein refund ya discount nahi de sakta aur koi promise nahi kar sakta. Delivery mein madad zaroor kar sakta hoon.", "मैं इस चैट में रिफंड या डिस्काउंट नहीं दे सकता और कोई वादा नहीं कर सकता। डिलीवरी में मदद कर सकता हूँ।", "இந்த உரையாடலில் ரீஃபண்ட் அல்லது தள்ளுபடி வழங்கவோ உறுதியளிக்கவோ முடியாது. டெலிவரியில் உதவ முடியும்.")
add("redirect", "Sorry, I can only help with your parcel's delivery.", "Sorry, main sirf aapke parcel ki delivery mein madad kar sakta hoon.", "क्षमा करें, मैं केवल आपके पार्सल की डिलीवरी में मदद कर सकता हूँ।", "மன்னிக்கவும், உங்கள் பார்சல் டெலிவரியில் மட்டுமே உதவ முடியும்.")
add("close_polite", "No problem. We'll close this for now; message us anytime if you need delivery help. Thank you!", "Koi baat nahi. Abhi ke liye hum ise band kar rahe hain; delivery madad chahiye to kabhi bhi message karein. Dhanyavaad!", "कोई बात नहीं। अभी इसे बंद कर रहे हैं; डिलीवरी में मदद चाहिए तो कभी भी संदेश करें। धन्यवाद!", "பரவாயில்லை. இப்போது இதை முடிக்கிறோம்; உதவி தேவைப்பட்டால் எப்போதும் செய்தி அனுப்புங்கள். நன்றி!")
add("reminder", "Reminder: your parcel (AWB {awb}) is waiting. Please reply so we can arrange delivery.", "Reminder: aapka parcel (AWB {awb}) wait kar raha hai. Delivery arrange karne ke liye kripya reply karein.", "अनुस्मारक: आपका पार्सल (AWB {awb}) प्रतीक्षा में है। डिलीवरी तय करने के लिए कृपया जवाब दें।", "நினைவூட்டல்: உங்கள் பார்சல் (AWB {awb}) காத்திருக்கிறது. டெலிவரி ஏற்பாடு செய்ய பதிலளியுங்கள்.")
add("tms_fail", "We couldn't complete this right now. Our team will follow up with you shortly.", "Abhi yeh complete nahi ho paya. Hamari team jaldi aapse sampark karegi.", "अभी यह पूरा नहीं हो सका। हमारी टीम जल्द आपसे संपर्क करेगी।", "இதை இப்போது முடிக்க இயலவில்லை. எங்கள் குழு விரைவில் தொடர்பு கொள்ளும்.")
add("already", "This request is already handled. If you need anything else, our team is here to help.", "Yeh request pehle hi handle ho chuki hai. Aur madad chahiye to hamari team hai.", "यह अनुरोध पहले ही निपट चुका है। और मदद चाहिए तो हमारी टीम है।", "இந்த கோரிக்கை ஏற்கனவே முடிந்தது. மேலும் உதவி தேவைப்பட்டால் எங்கள் குழு இருக்கிறது.")
add("menu",
 "Hi! How can I help with your parcel? Reply with a number:\n1. Reschedule Delivery\n2. Change Address\n3. Talk to Executive\n4. Others",
 "Hi! Main aapke parcel mein kaise madad kar sakta hoon? Number likhein:\n1. Delivery Reschedule\n2. Address Badlein\n3. Executive se Baat\n4. Others",
 "नमस्ते! मैं आपके पार्सल में कैसे मदद कर सकता हूँ? नंबर भेजें:\n1. डिलीवरी रीशेड्यूल\n2. पता बदलें\n3. एग्जीक्यूटिव से बात\n4. अन्य",
 "வணக்கம்! உங்கள் பார்சலுக்கு எப்படி உதவலாம்? எண்ணை அனுப்புங்கள்:\n1. டெலிவரி தேதி மாற்று\n2. முகவரி மாற்று\n3. அதிகாரியுடன் பேசு\n4. பிற")
add("handoff",
 "Sure, I'm connecting you to an executive. Someone from our team will reply here shortly.",
 "Theek hai, main aapko executive se connect kar raha hoon. Hamari team jaldi yahin reply karegi.",
 "ठीक है, मैं आपको एग्जीक्यूटिव से जोड़ रहा हूँ। हमारी टीम जल्द यहीं जवाब देगी।",
 "சரி, உங்களை அதிகாரியுடன் இணைக்கிறேன். எங்கள் குழு விரைவில் இங்கே பதிலளிக்கும்.")
add("ask_other",
 "Sure, please share your delivery issue or question in one message and I'll help.",
 "Zaroor, apni delivery problem ya sawaal ek message mein likhein, main madad karunga.",
 "जरूर, अपनी डिलीवरी समस्या या सवाल एक संदेश में लिखें, मैं मदद करूँगा।",
 "நிச்சயமாக, உங்கள் டெலிவரி பிரச்சனை அல்லது கேள்வியை ஒரு செய்தியில் எழுதுங்கள், உதவுகிறேன்.")
SL = {"en": dict(morning="morning", afternoon="afternoon", evening="evening"), "hing": dict(morning="subah", afternoon="dopahar", evening="shaam"),
      "hi": dict(morning="सुबह", afternoon="दोपहर", evening="शाम"), "ta": dict(morning="காலை", afternoon="மதியம்", evening="மாலை")}
def t(lang, key, **kw):
    d = T[key]; s = d.get(lang) or d["en"]
    if "slot" in kw: kw["slot"] = SL.get(lang, SL["en"]).get(kw["slot"], kw["slot"])
    return s.format(**kw)
