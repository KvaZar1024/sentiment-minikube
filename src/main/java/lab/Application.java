package lab;

import java.util.*;
import java.util.regex.Pattern;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@SpringBootApplication
@RestController
public class Application {
    private static final Pattern WORD = Pattern.compile("[\\p{L}]+");
    private static final List<String> LABELS = List.of("positive", "negative", "neutral");
    private static final List<String> TRAINING = List.of(
        "hello welcome great excellent love happy amazing good wonderful fantastic thank enjoy perfect awesome привет отлично супер люблю рад замечательно хорошо прекрасно спасибо",
        "bad terrible awful hate poor sad horrible broken worst disappointing unhappy angry плохо ужасно кошмар ненавижу грустно отвратительно сломан ужас худший",
        "today tomorrow table book weather message document report meeting ordinary neutral data сегодня завтра стол книга документ отчёт встреча погода данные"
    );

    private final List<Map<String, Integer>> counts = new ArrayList<>();
    private final Set<String> vocabulary = new HashSet<>();
    private final int[] totals = new int[LABELS.size()];

    public Application() {
        for (int i = 0; i < TRAINING.size(); i++) {
            var words = WORD.matcher(TRAINING.get(i)).results().map(m -> m.group()).toList();
            var frequencies = new HashMap<String, Integer>();
            for (String word : words) {
                vocabulary.add(word);
                frequencies.merge(word, 1, Integer::sum);
            }
            counts.add(Map.copyOf(frequencies));
            totals[i] = words.size();
        }
    }

    public static void main(String[] args) {
        SpringApplication.run(Application.class, args);
    }

    @GetMapping("/api/sentiment")
    public Map<String, String> sentiment(@RequestParam String text,
            jakarta.servlet.http.HttpServletResponse response) {
        if (text.isBlank() || text.length() > 4096) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Expected 1–4096 characters");
        }
        response.setHeader("X-Served-By", System.getenv().getOrDefault("HOSTNAME", "local"));
        var words = WORD.matcher(text.toLowerCase(Locale.ROOT)).results()
            .map(m -> m.group()).filter(vocabulary::contains).toList();
        if (words.isEmpty()) return Map.of("sentiment", "neutral");

        int bestClass = 0;
        double bestScore = Double.NEGATIVE_INFINITY;
        for (int i = 0; i < LABELS.size(); i++) {
            double score = 0;
            for (String word : words) {
                score += Math.log((counts.get(i).getOrDefault(word, 0) + 1.0)
                    / (totals[i] + vocabulary.size()));
            }
            if (score > bestScore) {
                bestClass = i;
                bestScore = score;
            }
        }
        return Map.of("sentiment", LABELS.get(bestClass));
    }
}