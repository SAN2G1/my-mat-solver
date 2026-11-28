# Python으로 만들어보는 SAT solver 

EOPL 방식을 참고해서 SAT 문제를 푸는 python solver 


구분되어 생각할 것은 인터프리터와 SAT solver의 역할이다. 

**인터프리터** : 주어진 환경에서 식을 평가함
    `value_of(formula, {"P" : False, "Q" : True})`

**SAT solver** : 식을 참으로 만드는 환경을 찾는다. 
    `solve(formula)`

[letlang](https://github.com/kwanghoon/Lecture_EOPL/tree/master/ch3/app/letlang)을 참고하여 Python 코드를 작성한다. 


## 처음 시작 

먼저, 고려해야 할 것들을 생각해보자면

1. AST의 구성 
2. 환경을 평가하는 함수
3. lexer, parser 추가
4. DPLL로 발전시키기

이렇게 생각된다. 

### 1) 논리식의 AST

우리가 표현해야 하는 명제 논리 구문은 다음과 같다. 
$$
\varphi ::= x \mid \varphi \land \varphi
\mid \varphi \lor \varphi \mid \neg\varphi \mid T \mid F
$$

Python에서는 다음 다섯 종류의 AST로 표현할 수 있다. 

| AST | 의미 | 예시 |
|---|---|---|
| `Bool(value)` | 참·거짓 상수 | `Bool(True)` |
| `Var(name)` | 논리 변수 | `Var("P")` |
| `Not(expr)` | 부정 | `Not(Var("P"))` |
| `And(left, right)` | 논리곱 | `And(Var("P"), Var("Q"))` |
| `Or(left, right)` | 논리합 | `Or(Var("P"), Var("Q"))` |

다시 말해, $$(P \lor Q) \land \neg P$$ 이러한 식이 있다고 한다면 AST를 아래와 같이 만들어 볼 수 있다. 

```
formula = And(
    Or(
        Var("P"), 
        Var("Q")
        ), 
    Not(Var("P"))
    )
```

이러한 데이터 AST에 관한 구현은 `expr.py`에 존재한다. 

### 2) 평가 함수 

주어진 AST를 탐색하면서 그 식의 결과를 가져오는 `value_of` 함수를 만들어야 한다. 

python의 match-case를 사용하면 하스켈과 비슷하게 만들어 볼 수 있다. 

```python 
def value_of(expr : Expr, env = {}) -> bool :
    match expr: 
        case Bool(value):
            return value
        case Var(name): 
            return env[name]
        case Not(expr): 
            return not value_of(expr, env)
        case And(left, right): 
            l_var = value_of(left, env)
            r_var = value_of(right, env)
            return l_var and r_var
        case Or(left, right):
            l_var = value_of(left, env)
            r_var = value_of(right, env)
            return l_var or r_var
        case _:
            raise ValueError(f"Unknown expression: {expr}")
```


이렇게 만든 함수를 가지고 아래와 같이 테스트를 해볼 수 있다. 

```python
if __name__ == "__main__":
    # (P ∨ Q) ∧ ¬P
    formula = And( Or(Var("P"), Var("Q")), Not(Var("P")) )
    env = {"P": True, "Q": False}

    print(value_of(formula, {"P": False, "Q": True}))   # True
    print(value_of(formula, {"P": True,  "Q": True}))   # False
    print(value_of(formula, {"P": False, "Q": False}))  # False
```

`value_of` 내부에서는 다음 과정이 진행된다. 

1. `formula`가 `And` 객체이므로 `case And(left, right)`에 들어간다. 
2. `left`에는 `Or(Var("P"), Var("Q"))`, `right`에는 `Not(Var("P"))`가 들어간다. 
3. 각각 left, right를 `value_of`를 다시 호출해서 값을 찾아오게 한다. 
4. left, right가 각각 구해지면 본 식도 계산해 최종 True/False를 출력한다. 


### 3) 환경을 만들어 평가하기 

다음으로 AST에 등장하는 변수 이름을 모으는 `variables_of(expr)`를 만든다. 

기대되는 행동은 `{"P", "Q"}`와 같은 변수들의 이름을 모아오는 것이다. 

변수가 `P`, `Q`라면 가능한 환경은 네 개이다. 

| P | Q | `(P ∨ Q) ∧ ¬P` |
|---|---|---|
| False | False | False |
| False | True | True |
| True | False | False |
| True | True | False |

이중 하나라도 식을 참으로 만들면 SAT을 반환하면 되고 전부 확인했는데 없으면 UNSAT을 반환하면 된다. 

그렇기에 어떤 변수들을 가지고 있는지 모아야 한다. 

```python
def variables_of(expr : Expr) -> set[str]:
    match expr: 
        case Bool(_) : return set()
        case Var(name) : return {name}
        case Not(expr) : return variables_of(expr)
        case And(left, right) : return variables_of(left) | variables_of(right) # 여기서 원소들이 합집합으로 합쳐짐
        case Or(left, right) : return variables_of(left) | variables_of(right)
        case _ : raise ValueError(f"Unknown expression: {expr}")
```

### 4) 만족하는 환경 탐색

이제 환경에 무엇이 있는지 탐색할 수 있으니. 
문제를 풀 수 있는 변수 값이 무엇이 있을지 탐색을 해야 한다. 

일단 처음에는 모든 경우의 수를 대입하여 풀어보는 brute-force하게 접근하는 solver를 생각해 볼 수 있다. 

알고리즘을 생각해 본다면
1. 위에서 제작한 `varialbes_of`를 이용하여 변수들을 구한다. 
2. 변수들에게 모든 경우의 수의 T/F를 대입한다. 
3. 대입한 환경을 가지고 `value_of` 함수로 평가한다. 
4. 반환된 값이 True면 SAT이고 그 외는 UNSAT으로 리턴한다. 

위 과정을 python코드로 옮기는 것은 쉬운 일이지만, 변수들을 어떻게 알고리즘으로 초기화를 할 것인가는 조금 생각해 볼만한 거리이다. 

내가 생각한 방법은 가능한 경우의 수가 2^n이므로 이만큼의 반복문을 돌아야 한다. 이때 이 횟수를 이진수로 변환 시켜 각 자리 숫자의 0과 1을 변수들에 대입한다면 모든 경우의 수를 빠짐 없이 대입할 수 있다는 것이다. 
"""
i가 0이면 0000 -> P=False, Q=False, R=False, S=False
i가 1이면 0001 -> P=False, Q=False, R=False, S=True
....
"""

```python 
def solve(expr) : 
    vars = variables_of(expr) 
    n = len(vars)
    for i in range(2**n) : 
        env = {} 
        for j, var in enumerate(vars) : 
            env[var] = bool((i >> (n-j-1) ) & 1) 
        if value_of(expr, env) : 
            return env
    return None
```
여기서 주의 할 것은 `env[var] = bool((i >> (n-j-1) ) & 1)` 이 부분이다. 쉬프트 연산을 할때 1을 빼주는 것은 range가 0~3까지의 범위를 표현하고 있기 때문이다. `(j+1)`을 해주어야 4번째 자릿 숫자를 가져올 수 있다. 

### 5) Lexer와 Parser

먼저, 어떤 입력을 받게 하고 싶을지 그 언어를 어떻게 하고 싶을지 생각을 해보았다. 

일단 기본 전제는 입력은 CNF 논리식 형태를 띄어야 한다는 것이다. 

`A and (not P or R ) and (P or not R)` 
이게 내가 기술하고 싶은 언어라고 하자. 

이 언어의 패턴을 정의 하여 기술 하는데 정규식을 사용하여 기술하고자 한다. 

위 언어를 토큰으로 나눠 Lexer가 문자열을 읽으며 각 토큰이 변수인지 연산자인지 괄호인지 구분하게 하고 싶다. 

먼저 토큰의 종류를 생각해보자. 위 언어에서 생각해 볼 수 있는 토큰들의 종류는 다음과 같다. 

`NAME`, `AND`, `OR`, `NOT`, `LPAREN`, `RPAREN`, `공백`  

이때 변수 이름을 읽는 정규식을 생각해보자. `[A-Za-z][A-Za-z0-9_]*` 이렇게 될 것이다. 
    이 정규식의 뜻은 첫 글자는 영문자이고 그 뒤에는 다시 영문자가 오거나 숫자가 오거나 `_`기호가 올 수 있다는 뜻이다. 
이 패턴으로 읽으면 `Q`, `R`, `value1`이와 같은 변수들을 읽을 수 있다.
그러나 다만 내가 원하는 `and`, `or`, `not`도 위 패턴에 속하게 된다. 

그래서 단어 전체를 읽은 뒤 예약어인지 확인하는 작업이 필요하다. 

이제 파서를 위한 문법을 정의 해야 한다. 

다시 위 예제로 이야기를 해보자. 
`A`, `(not P or R)`, `(P or not R)` 이걸 하나의 절로 보았을 때 
이 세가지 절들은 `and` 로만 연결되어야 하고 절 내부에는 `or`로 되어 있어야 한다. 

이를 입력 문법으로 적으면 다음과 같다. 

"""
논리식 ::= 절 ("and" 절)* 

절 ::= 리터럴
    | "(" 절 ("or" 절)* ")"

리터럴 ::= NAME
    | "not" NAME
    | "true"
    | "false"
"""

시작은 논리식이여야 한다. 
그리고 논리식은 하나의 항이 오고 `"and" 절`이 0번 이상 이어질 수 있다. 
절은 리터럴이 될 수 있고 `"(" 절`이 오고 `"or" 절`이 0번 이상 이어질 수 있고 `")"`로 마무리 된다. 
다시 리터럴은 `NAME`이 되거나 `"not" NAME`이 되거나 한다. 


Lexer의 역할은 문자열을 읽고 변수, 연산자, 괄호 등의 토큰으로 나누는 역할을 해야 한다. 
Parser는 토큰의 순서가 CNF 문법에 맞는지 검사하고 AST를 만들면 된다. 

이제 Lexer를 만들어보자. 
구현의 자세한 내용은 `lexer.py`에 있다. 

여기서 살펴볼 주요 내용은 두가지다. 

먼저, 긴 string 문자열에서 토큰으로 잘게 나누는 작업이다.
` match = TOKEN_PATTERN.match(input_string, pos)` 이 내용은 현재 위치 `pos`에서 시작하는 토큰을 찾는 부분이다. 
해당 위치에서 읽을 수 없으면, 우리가 정규 표현식으로 만들어둔 `r"[A-Za-z][A-Za-z0-9_]*|[(),]"`에 해당하지 않아서 일치하지 않은 것이다. 

이렇게 읽으면 "and", "a", "value"와 같은 하나의 토큰으로 반환하게 된다. 

그 다음 해야할 일은 방금 읽은 토큰의 종류를 결정하는 것이다. 
`kind = KEYWORDS.get(text, SYMBOLS.get(text, "NAME"))` 이 내용이 읽은 문자열의 종류를 결정한다. 
이 코드는 파이썬 딕셔너리의 `get()` 메서드를 중첩하여 사용한 코드로 우선 순위에 따라 특정 단어(`text`)가 어떤 종류의 토큰인지 분류하게 된다. 

`dict.get(key, default)`의 구조를 가지고 있는데 `get()`함수는 딕셔너리에 `key`가 존재하면 그 값을 반환한다. 
만약 `key`가 존재하지 않으면 에러를 내는 대신, 뒤에 적어둔 `default`값을 반환한다. 

먼저 `KEYWORDS.get()`을 먼저 시도해서 `KEYWORD`에 작성해 둔 문자열인지 검사를 한다. 
여기에 해당사항이 없으면 `SYMBOLS.get()`을 살펴보고 여기도 없으면 `NAME`으로 배정한다. 

이렇게 탐색한 토큰들은 리스트로 반환된다. 

이 다음으로 해야할 일은 토큰의 순서가 CNF 문법에 맞는지 확인하고 AST를 만드는 작업이다. 

기억해야 할 것은 위에서 작성했던 우리의 문법이다. 

구현 사항은 `parser.py`에 구현되어 있다. 


## 통합하기 

이제 입력을 우리의 문법을 가진 언어로 입력을 주어 풀 수 있게 해보자. 

my-solver.py를 만들고 거기에 입력을 넣으면 lexer와 parser가 ast를 만들고
그 입력이 solver에게 들어가서 solver가 모든 경우의 수에 대해 value_of함수로 값을 구해보고 
구해지는 값의 환경을 반환해 주면 SAT이고 아니면 UNSAT일 것이다. 

# DPLL으로의 확장

DPLL의 추론과정은 불 상수 전파(BCP, Boolean Constant Propagation)을 이용한다. 

주어진 논리식의 변수 P를 모두 T로 대체하여 새로 나타난 단위절을 다시 T로 대체하는 과정을 반복한다. 

그리하여 최종 논리식이 T가 나오면 Satisfiable이 되고 F이면 Unsatisfiable이 된다. 

위 과정의 알고리즘은 아래와 같다. 

## Algorithm 1: DPLL

**Data:** CNF 절의 공식 F  
**Result:** ⊨ F 또는 UNSAT

### 불 상수 전파 (BCP)

while F 안에 단위 절 (l)이 있을 때 do
- F를 F[l ↦ true]로 둔다.

if F가 true then return SAT

### 탐색

for F의 모든 변수 p에 대해 do
- If DPLL(F[p ↦ true])가 SAT then return SAT
- If DPLL(F[p ↦ false])가 SAT then return SAT

return UNSAT

### 결과 모델

결과가 SAT일 때 DPLL이 반환하는 모델 I는, BCP와 탐색이 SAT을 반환하기까지 수행한 변수 대입들([l ↦ T], [p ↦ T])의 열에 암묵적으로 저장된다.


이 과정을 `solver.py`에 `dpll()` 함수에 적용시켜보자. 


## 구현 

내가 DPLL을 이해한 바로는 단위 절을 쉽게 풀 수 있는 변수를 하나 찾고, 그 변수를 가지고 탐색을 확장해 나가는 것이다. 

어떤 변수들의 값을 강제할 수 있는지를 찾는 것이 중요할 것이라 생각된다. 

가장 먼저 세워볼 목표는 `dpll()`에 단위 전파를 구현하는 것이다. 이미 참인 절은 건너 뛰고, 
참인 항 없이 미정 리터럴이 하나만 남으면 그 리터럴이 참이 되도록 변수 값을 정한다. 

그전에 `interp.py`의 `value_of` 함수를 하나 고치고 가야 한다. 

```python
case Not(expr): 
    return not value_of(expr, env)
"""위가 원래 코드, 아래가 수정된 코드 """
case Not(expr): 
    ret = value_of(expr, env)
    if ret == None : return None 
    else : 
        return not ret
```
이렇게 변경한 이유는 Python에서 `None`에 대한 처리 때문이다. 만약 `value_of`의 반환 결과가 `None`인 경우에 기대하는 값은 None으로 남아 있는 것인데, 
`Not None`은 파이썬에서 True로 되므로 이 값을 고쳐야 이후에 우리가 할 작업이 편해진다. 


### dpll()
이미 구현을 완료 했고, top-down으로 어떻게 구현했는지 살펴보자. 

```python 
def dpll(expr: Expr, env=None):
    initial = set_environment(expr)
    if env is not None:
        initial.update(env)
    return search(clauses_of(expr), initial)
```

`set_environment`는 식에서 변수들을 찾아서 값들을 일단 None으로 다 초기화해주는 함수이다. 

그러므로 dpll에서 가장 주의 깊게 봐야하는 곳은 `return search(clauses_of(expr), initial)`이다. 
이때 두가지 함수가 호출된다. `search`, `clauses_of` 이다. 

먼저 `clauses_of` 함수는 식을 분리하는 함수이다. 
식에서 and 함수를 기준으로 절을 기준으로 분리하고 리터럴을 수집하는 함수이다. 

그래야 해당 절에서 값이 강제되는지 찾을 수 있기 때문이다. 

``` py
def clauses_of(expr:Expr) -> list[list[Expr]] : 
    match expr: 
        case And( left, right ): 
            return clauses_of(left) + clauses_of(right)
        case _ : 
            return [literals_of(expr)]
```
좀 더 자세히 설명하자면 `clauses_of`는 절을 분리하고 `literals_of`가 리터럴을 가져오는 함수이다. 
그래서 반환되는 결과를 살펴보면 `[[P, Q], [not Q]]`와 같은 방식으로 분리가 되어 반환된다. 


그 다음으로 `search`는 탐색과 백트래킹을 접목한 함수이다.

`search(clauses, env)`를 호출할 때마다 같은 질문을 한다. 
지금까지 `env`에 정한 값을 유지하면서 모든 절을 참으로 만들 수 있을까? 

가능하면 그렇게 완성한 환경을 반환하고, 불가능하면 `None`을 반환한다. 
예를 들어 `env["P"]`에 들어 있는 `None`은 “아직 P를 정하지 않았다”는 뜻이다. 
그러나 `search`가 반환한 `None`은 “이번 선택으로는 해를 만들 수 없다”는 뜻이다.

``` python
def search(clauses, env) : 
    if not propagte(clauses, env) : 
        return None 

    all_satisfied = all ( 
        any(value_of(lit, env) is True for lit in clause 
        )for clause in clauses
    )

    if all_satisfied : #모든 절이 참일 때 
        return { name : value is True for name, value in env.items()}

    name = next(name for name, value in env.items() if value is None)

    for guess in (True, False):
        branch = env.copy()
        branch[name] = guess
        result = search(clauses, branch)
        if result is not None:
            return result

    return None
``` 

이때 `propagte`는 값을 전파하는 함수이다. 
``` py
def propagte(clauses, env) : 
    while True : 
        changed = False 

        for clause in clauses : 
            if all(value_of(lit, env) is False for lit in clause): 
                return False # 이 절이 전부 거짓이므로 거짓임 

            forced = unit_literal(clause, env) 
            if forced is not None : 
                assign_literal(forced, env) 
                changed = True 
        if not changed: 
            return True # 지금까진 충돌없이 전파가 끝났음을 의미 
```
충돌이 없는지 검사하고 충돌이 없고 새로 강제되는 값이 없을 때까지 전파하는 함수이다. 

#### 전파가 끝나면 무엇을 확인해야 할까?

`propagte`가 `False`를 반환했다면 모든 리터럴이 거짓인 절을 발견한 것이다. 남은 변수에 어떤 값을 넣어도 그 절을 살릴 수 없으므로 `search`는 곧바로 `None`을 반환한다. `True`를 반환했다면 지금까지의 대입에 충돌이 없고 더 전파할 값이 없다는 뜻이다. 이때는 아직 만족되지 않은 절이 남아 있을 수 있다.

그래서 다음 줄에서 `all_satisfied`를 구한다. 안쪽의 `any(...)`는 절 하나에 참인 리터럴이 있는지, 바깥의 `all(...)`은 모든 절이 그렇게 만족되는지 확인한다. 
모든 절에 이미 참인 리터럴이 있다면 남은 미정 변수는 어느 쪽으로 정해도 된다. `value is True`는 이때 남은 `None`을 `False`로 채워 완성된 환경을 반환하기 위한 표현이다.

#### 한 분기의 재귀 호출이 실패하면 어디로 돌아올까?

충돌도 없고 아직 모든 절이 만족되지도 않았다면, `next(...)`로 값이 `None`인 변수 하나를 고른다. 
예를 들어 `P`를 골랐다면 `for guess in (True, False)`의 첫 반복에서는 `P=True`로 가정한다. `result = search(clauses, branch)`에 도달한 부모 호출은 그 줄에서 자식 호출의 결과를 기다린다.

다음 식에서 직접 따라가 보자. 처음에는 `P`와 `Q` 모두 미정이고, 예제에서는 `P`를 먼저 고른다고 하자.

```text
(not P or Q) and (not P or not Q) and (P or not Q)
```

| 호출 | 단위 전파에서 일어나는 일 | 다음 동작 |
|---|---|---|
| 부모 호출 | 세 절 모두 미정인 리터럴이 둘이라 강제할 값이 없다. | `P`를 골라 첫 번째 자식 호출을 시작한다. |
| 첫 번째 자식, `P=True` | 첫 번째 절 때문에 `Q=True`가 된다. 그러면 두 번째 절의 `not P`와 `not Q`가 모두 거짓이다. | 충돌이므로 부모에게 `None`을 반환한다. |
| 두 번째 자식, `P=False` | 앞의 두 절은 `not P` 덕분에 이미 참이다. 세 번째 절에서 `not Q`가 참이어야 하므로 `Q=False`가 된다. | 모든 절이 참이므로 `{"P": False, "Q": False}`를 반환한다. |

첫 번째 자식이 끝나면 부모의 `result`에 `None`이 들어간다. 따라서 `if result is not None`을 건너뛰고 같은 부모 호출의 `for`문이 다음 값인 `False`로 넘어간다. 이 동작이 백트래킹이다. 매 반복마다 `branch = env.copy()`를 하므로 첫 번째 자식에서 강제한 `Q=True`는 그 자식의 복사본에만 남는다. 두 번째 자식은 부모의 `Q=None`에서 출발해 `Q=False`를 정할 수 있다.

두 번째 자식이 해를 반환하면 이번에는 부모의 `if result is not None`이 참이 되어 `return result`로 같은 해를 돌려준다. 반대로 두 값 모두 실패하면 반복문 아래의 마지막 `return None`에 도달한다. 아무 값도 정하지 않고 시작한 맨 바깥 호출까지 `None`이 돌아왔을 때 전체 식을 UNSAT이라고 판단한다.


이제 적당히 my-solver.py에서 dpll을 호출하도록 변경하면 완성이다. 

