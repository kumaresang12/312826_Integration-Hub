## Java source code rules

### Reading a Java file

- Note the package declaration — it encodes the module/layer (e.g. `com.example.controller`, `com.example.repository`).
- Note all imports to identify dependencies: Spring, JPA, Lombok, Jackson, etc.
- Identify the class type before converting:
  - `@RestController` / `@Controller` — HTTP layer; maps to route handlers.
  - `@Service` — business logic layer; maps to a service class or module.
  - `@Repository` / `@JpaRepository` — data layer; maps to ORM models or DAOs.
  - `@Component` — generic bean; maps to a dependency-injected utility class.
  - `@Entity` — database model; maps to an ORM model (preserve table/column names — see database.md).
  - `interface` — contract; maps to an abstract base class, TypeScript interface, or Python Protocol.
  - `enum` — named constants; map to an enum in the target language.
  - `record` (Java 16+) — immutable value object; maps to a dataclass / frozen dataclass / TypeScript readonly type.

### Mapping Java constructs

| Java construct | Target equivalent |
|---|---|
| `@GetMapping("/path")` | GET route handler |
| `@PostMapping("/path")` | POST route handler |
| `@RequestBody MyDto dto` | Parse request body into an equivalent DTO/schema |
| `@PathVariable String id` | Path parameter |
| `@RequestParam String q` | Query parameter |
| `ResponseEntity<T>` | Return type wrapper — unwrap and return the body with the status code |
| `Optional<T>` | Nullable / Optional type in target; always handle the empty case |
| `List<T>` / `Set<T>` / `Map<K,V>` | Typed list / set / dict in target |
| `Stream.filter().map().collect()` | List comprehension, map/filter, or equivalent functional chain |
| `CompletableFuture<T>` / `@Async` | async/await in target language |
| `throws CheckedException` | Explicit try/catch or error return in target |
| `synchronized` block | Lock / mutex in target |
| Lombok `@Data` | Generate getters, setters, equals, hashCode — expand them explicitly in target |
| Lombok `@Builder` | Builder pattern — convert to keyword constructor or dataclass |
| Lombok `@Slf4j` | Import the target language's standard logger |

### Generics

- Preserve the generic type parameter intent — `List<Order>` should become a typed list of Order equivalents, not an untyped list.
- If the target language lacks generics (older Python without hints), add a comment documenting the expected element type.

### Spring dependency injection

- Spring injects beans via constructor injection or `@Autowired`. In the target, represent this as constructor parameters, function arguments, or a DI framework equivalent (FastAPI `Depends`, NestJS providers, etc.).
- Do not call `new` on injected services in the converted code — preserve the injection boundary.

### Exception handling

- Java checked exceptions (`throws IOException`) are enforced at compile time. In the target language, replicate the intent: the caller must handle the failure case.
- Map `RuntimeException` subclasses to unchecked errors / exceptions in the target.
- Preserve HTTP status codes from `ResponseEntity` or `@ResponseStatus` — a 404 must remain a 404.
