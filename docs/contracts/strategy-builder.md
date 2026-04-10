# Strategy Builder Contract

## Purpose

Defines the visual-rule schema used by the backtest UI and the compiler that transforms UI data into a safe AST.

## Rule Tree Schema

```json
{
  "buy": {
    "type": "group",
    "logic": "AND",
    "children": [
      {
        "type": "condition",
        "left": "macd",
        "operator": ">",
        "right": {"kind": "literal", "value": 0}
      }
    ]
  },
  "sell": {
    "type": "group",
    "logic": "OR",
    "children": []
  }
}
```

## Supported Operators

- `>`
- `>=`
- `<`
- `<=`
- `==`
- `!=`
- `cross_above`
- `cross_below`

## Validation Rules

- Each root must be a `group`.
- `logic` must be `AND` or `OR`.
- Conditions must reference existing columns at evaluation time.
- Literal values must be numeric, boolean, or strings accepted by the comparator.
- Invalid schemas raise `StrategyValidationError`.

## Compiler Output

- `StrategyCompiler.compile(rule_tree) -> CompiledStrategy`
- Compiled strategies expose `evaluate(frame, index) -> TradingDecision`
- No raw `eval` or dynamic code execution is allowed
