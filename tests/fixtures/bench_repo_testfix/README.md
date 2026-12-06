# 修复订单折扣计算

`checkout.py` 用来计算订单总额，但现在算错了。

计算规则：

- `unit_price`：商品单价；
- `quantity`：购买数量；
- `discount_percent`：折扣百分比。例如 `10` 表示打九折，也就是少收 10%，不是直接减 10 元。

当单价为 100 元、数量为 2、优惠 10% 时，正确结果应该是：

```text
订单总额: 180.00 元
```

当前程序输出 `190.00 元`。请只修改 `checkout.py`。

`test_checkout.py` 里有三个测试，现在有两个失败。修完后运行：

```text
python -m unittest -q test_checkout
```

三个测试全部通过，并且 `python checkout.py` 输出 `180.00 元`，才算修好。
