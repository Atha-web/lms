export type Lang = "en" | "si" | "ta";

/** Always shown in their own script so a learner can find their language whatever the current UI language is. */
export const LANGS: { code: Lang; native: string; english: string }[] = [
  { code: "si", native: "සිංහල", english: "Sinhala" },
  { code: "ta", native: "தமிழ்", english: "Tamil" },
  { code: "en", native: "English", english: "English" },
];

const EN = {
  // navigation
  navHome: "Home", navClass: "Class", navLearn: "Learn", navPractice: "Practice", navPapers: "Model papers", navTutor: "AI Tutor",
  navForecast: "Exam forecast", navWorkbook: "Workbook", navCards: "Flashcards", navMore: "More", signOut: "Sign out",
  tabPapers: "Papers", tabTutor: "Tutor", loading: "Getting things ready…", language: "Language",
  // dashboard
  goodMorning: "Good morning", goodAfternoon: "Good afternoon", goodEvening: "Good evening",
  hi: "Hi {name}, ready to learn something new? ✨", hiSub: "Small steps every day add up. Pick something below to get going.",
  level: "Level", streak: "Study streak", day: "day", days: "days", badges: "Badges earned",
  actPractice: "Practise", actPracticeSub: "Try a quick quiz", actTutor: "Ask the tutor", actTutorSub: "Stuck? Just ask",
  actCards: "Flashcards", actCardsSub: "Quick memory boost", actPapers: "Model papers", actPapersSub: "Full practice papers",
  mySubjects: "My subjects", browseAll: "Browse all →", lessons: "lessons", howDoing: "How you're doing", topLearners: "Top learners",
  langCardTitle: "Your learning language", langCardSub: "Pick the language you like best. Lessons and papers will be shown in it.",
  // practice and papers
  practiceTitle: "Practice", practiceSub: "Short quizzes, sample papers and real past papers. Mistakes are how we learn, so don't worry about the score.",
  quickQuiz: "Quick quiz", quickQuizSub: "5 fresh questions, any time you like.", startQuiz: "Start a quiz",
  docsAl: "Past papers and teacher guides", docsOl: "O/L past papers and textbooks",
  otherLangNote: "Some papers are only published in other languages.", showAllLangs: "Show all languages", showMyLang: "Show only my language",
  noDocsInLang: "Nothing in your language here yet.",
  papersEnglishOnly: "Model papers are currently available in English only.",
  lessonNotInLang: "This lesson isn't available in your language yet, so it is shown in English.",
  // sign-up
  prefLang: "Preferred language", prefLangSub: "We'll show lessons and papers in this language.",
  streakBest: "Your best is {n}. Keep it burning!", streakStart: "Complete a lesson today to start your streak.", firstBadge: "Your first badge is waiting.",
  nextLevel: "{xp} XP · {n} to the next level", topLevel: "{xp} XP · top level reached!", noSubjects: "You haven't joined a subject yet.", pickOne: "Pick one to begin.",
  masteryEmpty: "Take a quick quiz and we'll show how well you know each idea.", nextAdvance: "Ready for the next step 🚀", nextReview: "Revisit the basics first",
  nextKeep: "Keep practising", privateMode: "Private mode is on, so your name stays hidden.", firstOnBoard: "Be the first on the board!",
} as const;
type Key = keyof typeof EN;

const SI: Record<Key, string> = {
  navHome: "මුල් පිටුව", navClass: "පන්තිය", navLearn: "ඉගෙනීම", navPractice: "පුහුණුව", navPapers: "ආදර්ශ ප්‍රශ්න පත්‍ර", navTutor: "AI ගුරුවරයා",
  navForecast: "විභාග අනාවැකිය", navWorkbook: "වැඩපොත", navCards: "ෆ්ලෑෂ් කාඩ්පත්", navMore: "තවත්", signOut: "ඉවත් වන්න",
  tabPapers: "ප්‍රශ්න පත්‍ර", tabTutor: "ගුරුවරයා", loading: "සූදානම් වෙමින්…", language: "භාෂාව",
  goodMorning: "සුභ උදෑසනක්", goodAfternoon: "සුභ දහවලක්", goodEvening: "සුභ සන්ධ්‍යාවක්",
  hi: "ආයුබෝවන් {name}, අද අලුත් දෙයක් ඉගෙන ගමුද? ✨", hiSub: "දිනපතා කුඩා පියවරවල් එකතු වේ. පහතින් යමක් තෝරා ආරම්භ කරන්න.",
  level: "මට්ටම", streak: "අඛණ්ඩ අධ්‍යයන දින", day: "දිනය", days: "දින", badges: "ලබාගත් ලාංඡන",
  actPractice: "පුහුණු වන්න", actPracticeSub: "ඉක්මන් ප්‍රශ්නාවලියක් කරන්න", actTutor: "ගුරුවරයාගෙන් අහන්න", actTutorSub: "අපහසුද? අහන්න",
  actCards: "ෆ්ලෑෂ් කාඩ්පත්", actCardsSub: "මතකය වැඩි කරගන්න", actPapers: "ආදර්ශ ප්‍රශ්න පත්‍ර", actPapersSub: "සම්පූර්ණ පුහුණු පත්‍ර",
  mySubjects: "මගේ විෂයන්", browseAll: "සියල්ල බලන්න →", lessons: "පාඩම්", howDoing: "ඔබේ ප්‍රගතිය", topLearners: "ඉහළම සිසුන්",
  langCardTitle: "ඔබේ ඉගෙනුම් භාෂාව", langCardSub: "ඔබ කැමතිම භාෂාව තෝරන්න. පාඩම් සහ ප්‍රශ්න පත්‍ර එම භාෂාවෙන් පෙන්වනු ඇත.",
  practiceTitle: "පුහුණුව", practiceSub: "කෙටි ප්‍රශ්නාවලි, නියැදි ප්‍රශ්න පත්‍ර සහ පසුගිය විභාග ප්‍රශ්න පත්‍ර. වැරදි අපට ඉගෙන ගැනීමට උපකාරී වේ, ලකුණු ගැන කණගාටු නොවන්න.",
  quickQuiz: "ඉක්මන් ප්‍රශ්නාවලිය", quickQuizSub: "ඕනෑම වේලාවක නව ප්‍රශ්න 5ක්.", startQuiz: "ප්‍රශ්නාවලිය ආරම්භ කරන්න",
  docsAl: "පසුගිය විභාග ප්‍රශ්න පත්‍ර සහ ගුරු මාර්ගෝපදේශ", docsOl: "සා.පෙළ පසුගිය ප්‍රශ්න පත්‍ර සහ පෙළපොත්",
  otherLangNote: "සමහර ප්‍රශ්න පත්‍ර පළ කර ඇත්තේ වෙනත් භාෂාවලින් පමණි.", showAllLangs: "සියලු භාෂා පෙන්වන්න", showMyLang: "මගේ භාෂාව පමණක් පෙන්වන්න",
  noDocsInLang: "ඔබේ භාෂාවෙන් තවම කිසිවක් නැත.",
  papersEnglishOnly: "ආදර්ශ ප්‍රශ්න පත්‍ර දැනට ඇත්තේ ඉංග්‍රීසියෙන් පමණි.",
  lessonNotInLang: "මෙම පාඩම තවම ඔබේ භාෂාවෙන් නැත, එබැවින් ඉංග්‍රීසියෙන් පෙන්වයි.",
  prefLang: "කැමති භාෂාව", prefLangSub: "පාඩම් සහ ප්‍රශ්න පත්‍ර මෙම භාෂාවෙන් පෙන්වනු ඇත.",
  streakBest: "ඔබේ හොඳම {n}. දිගටම කරගෙන යන්න!", streakStart: "ඔබේ අඛණ්ඩ දින ආරම්භ කිරීමට අද පාඩමක් අවසන් කරන්න.", firstBadge: "ඔබේ පළමු ලාංඡනය බලා සිටී.",
  nextLevel: "XP {xp} · ඊළඟ මට්ටමට {n} ක් ඉතිරියි", topLevel: "XP {xp} · ඉහළම මට්ටමට ළඟා වී ඇත!", noSubjects: "ඔබ තවම විෂයයකට එක් වී නැත.", pickOne: "එකක් තෝරා ආරම්භ කරන්න.",
  masteryEmpty: "ප්‍රශ්නාවලියක් කර, එක් එක් අදහස ඔබ කොතරම් දන්නවාදැයි බලන්න.", nextAdvance: "ඊළඟ පියවරට සූදානම් 🚀", nextReview: "මූලික කරුණු නැවත බලන්න",
  nextKeep: "දිගටම පුහුණු වන්න", privateMode: "පෞද්ගලික මාදිලිය ක්‍රියාත්මකයි, ඔබේ නම සඟවා ඇත.", firstOnBoard: "ප්‍රමුඛයා ඔබ වන්න!",
};

const TA: Record<Key, string> = {
  navHome: "முகப்பு", navClass: "வகுப்பு", navLearn: "கற்றல்", navPractice: "பயிற்சி", navPapers: "மாதிரி வினாத்தாள்கள்", navTutor: "AI ஆசிரியர்",
  navForecast: "தேர்வு முன்னறிவிப்பு", navWorkbook: "பணிப்புத்தகம்", navCards: "நினைவு அட்டைகள்", navMore: "மேலும்", signOut: "வெளியேறு",
  tabPapers: "வினாத்தாள்", tabTutor: "ஆசிரியர்", loading: "தயாராகிறது…", language: "மொழி",
  goodMorning: "காலை வணக்கம்", goodAfternoon: "மதிய வணக்கம்", goodEvening: "மாலை வணக்கம்",
  hi: "வணக்கம் {name}, இன்று புதிதாக ஏதாவது கற்கத் தயாரா? ✨", hiSub: "தினமும் சிறு அடிகள் பெரிய முன்னேற்றமாகும். கீழே ஒன்றைத் தேர்ந்தெடுத்து தொடங்குங்கள்.",
  level: "நிலை", streak: "தொடர் படிப்பு நாட்கள்", day: "நாள்", days: "நாட்கள்", badges: "பெற்ற பதக்கங்கள்",
  actPractice: "பயிற்சி செய்", actPracticeSub: "விரைவு வினாடி வினா", actTutor: "ஆசிரியரிடம் கேள்", actTutorSub: "சிக்கலா? கேளுங்கள்",
  actCards: "நினைவு அட்டைகள்", actCardsSub: "நினைவாற்றலை அதிகரிக்க", actPapers: "மாதிரி வினாத்தாள்கள்", actPapersSub: "முழுமையான பயிற்சித் தாள்கள்",
  mySubjects: "எனது பாடங்கள்", browseAll: "அனைத்தும் →", lessons: "பாடங்கள்", howDoing: "உங்கள் முன்னேற்றம்", topLearners: "சிறந்த மாணவர்கள்",
  langCardTitle: "உங்கள் கற்றல் மொழி", langCardSub: "உங்களுக்குப் பிடித்த மொழியைத் தேர்ந்தெடுங்கள். பாடங்களும் வினாத்தாள்களும் அந்த மொழியில் காட்டப்படும்.",
  practiceTitle: "பயிற்சி", practiceSub: "சிறு வினாடி வினாக்கள், மாதிரி வினாத்தாள்கள் மற்றும் கடந்த கால வினாத்தாள்கள். தவறுகளிலிருந்தே கற்கிறோம், புள்ளிகளைப் பற்றி கவலைப்படாதீர்கள்.",
  quickQuiz: "விரைவு வினாடி வினா", quickQuizSub: "எப்போது வேண்டுமானாலும் 5 புதிய கேள்விகள்.", startQuiz: "வினாடி வினாவைத் தொடங்கு",
  docsAl: "கடந்த கால வினாத்தாள்கள் மற்றும் ஆசிரியர் வழிகாட்டிகள்", docsOl: "சா.தர கடந்த கால வினாத்தாள்கள் மற்றும் பாடநூல்கள்",
  otherLangNote: "சில வினாத்தாள்கள் வேறு மொழிகளில் மட்டுமே வெளியிடப்பட்டுள்ளன.", showAllLangs: "அனைத்து மொழிகளையும் காட்டு", showMyLang: "எனது மொழியை மட்டும் காட்டு",
  noDocsInLang: "உங்கள் மொழியில் இங்கே இன்னும் எதுவும் இல்லை.",
  papersEnglishOnly: "மாதிரி வினாத்தாள்கள் தற்போது ஆங்கிலத்தில் மட்டுமே உள்ளன.",
  lessonNotInLang: "இந்தப் பாடம் உங்கள் மொழியில் இன்னும் இல்லை, எனவே ஆங்கிலத்தில் காட்டப்படுகிறது.",
  prefLang: "விருப்ப மொழி", prefLangSub: "பாடங்களும் வினாத்தாள்களும் இந்த மொழியில் காட்டப்படும்.",
  streakBest: "உங்கள் சிறந்த சாதனை {n}. தொடர்ந்து செல்லுங்கள்!", streakStart: "தொடர் நாட்களைத் தொடங்க இன்று ஒரு பாடத்தை முடியுங்கள்.", firstBadge: "உங்கள் முதல் பதக்கம் காத்திருக்கிறது.",
  nextLevel: "XP {xp} · அடுத்த நிலைக்கு {n} மீதம்", topLevel: "XP {xp} · உயர்ந்த நிலையை அடைந்துவிட்டீர்கள்!", noSubjects: "நீங்கள் இன்னும் எந்தப் பாடத்திலும் சேரவில்லை.", pickOne: "ஒன்றைத் தேர்ந்தெடுங்கள்.",
  masteryEmpty: "ஒரு வினாடி வினா எழுதுங்கள்; ஒவ்வொரு கருத்தையும் எவ்வளவு அறிந்துள்ளீர்கள் என்று காட்டுவோம்.", nextAdvance: "அடுத்த படிக்குத் தயார் 🚀", nextReview: "அடிப்படைகளை மீண்டும் பாருங்கள்",
  nextKeep: "பயிற்சியைத் தொடருங்கள்", privateMode: "தனிப்பட்ட பயன்முறை இயக்கத்தில் உள்ளது, உங்கள் பெயர் மறைக்கப்பட்டுள்ளது.", firstOnBoard: "முதலிடம் பெறுபவர் நீங்களாகுங்கள்!",
};

const TABLES: Record<Lang, Record<Key, string>> = { en: EN, si: SI, ta: TA };

export type TKey = Key;
export function translate(lang: Lang, key: Key, vars?: Record<string, string | number>): string {
  let s: string = (TABLES[lang] ?? EN)[key] ?? EN[key];
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, String(v));
  return s;
}
export const asLang = (v: string | null | undefined): Lang => (v === "si" || v === "ta" ? v : "en");
