# সেটআপ গাইড

## ১. প্রয়োজনীয় তথ্য
- Telegram-এর `@BotFather` থেকে বট টোকেন নিন।
- নিজের Telegram numeric user ID নিন (বট চালু হওয়ার পর `/myid` বা আপনার বর্তমান বটের নির্দেশনা অনুযায়ী)।
- `.env.example` কপি করে `.env` তৈরি করুন এবং `BOT_TOKEN`, `ADMIN_ID` পূরণ করুন।
- চ্যানেল/গ্রুপ ফিচার ব্যবহার করলে `CHANNEL_ID`, `LOG_CHANNEL_ID` ও বটের admin permission ঠিক করুন।
- সেলস সহকারীর জন্য `ADMIN_WHATSAPP` ঐচ্ছিক; নম্বর দিলে দাম/অর্ডার সংক্রান্ত প্রশ্নে WhatsApp link দেখাবে।
- `product_info.txt`-এ নিজের পণ্যের সত্য তথ্য দিন। উদাহরণ/ফাঁকা ঘর বদলে দিন। দাম, অফার বা অযাচাইকৃত তথ্য লিখবেন না।

## ২. চালু করা
Python 3.10 বা নতুন সংস্করণ ব্যবহার করুন।

Linux/Termux:
```bash
chmod +x start.sh
./start.sh
```

Windows:
```bat
start.bat
```

Docker:
```bash
docker compose up -d --build
```

## ৩. ফ্রি সেলস সহকারী
- ব্যক্তিগত চ্যাটে সাধারণ টেক্সট এবং `/ask প্রশ্ন`-এ উত্তর দেয়।
- দাম/পেমেন্টের প্রশ্নে অ্যাডমিনের WhatsApp যোগাযোগ দেখায় (নম্বর সেট করা থাকলে)।
- পণ্যের নির্দিষ্ট তথ্য `product_info.txt` থেকে নেয়।
- এটি keyword/rule-based local assistant, ChatGPT/Claude-এর মতো generative AI নয়। কোনো Anthropic/OpenAI API key বা paid AI subscription লাগে না।
- `AI_DAILY_LIMIT` কেবল দৈনিক spam control; এটি paid plan নয়।

## ৪. পরীক্ষা
```bash
python -m unittest discover -v
```

## ৫. ফ্রি হোস্টিং সম্পর্কে জরুরি কথা
কোডে কোনো payment, premium বা VIP ব্যবস্থা নেই। তবে free hosting provider-এর sleep, usage, storage ও uptime সীমা থাকতে পারে। তাই এই প্রকল্পের ZIP কোনো নির্দিষ্ট provider-এ ২৪/৭ বিনামূল্যে চালু থাকার নিশ্চয়তা দেয় না।

## ৬. নিরাপত্তা
- `.env`-এ Bot Token থাকে। এটি কাউকে পাঠাবেন না এবং repository-তে commit করবেন না।
- ZIP-এ `.env` নেই; `.env.example` থেকে নিজে তৈরি করুন।
- বট টোকেন ফাঁস হলে BotFather থেকে revoke করে নতুন token নিন।
