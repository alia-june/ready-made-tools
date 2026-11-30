# Analysis — R2

R2 targets two R1 limitations without increasing the number of mutable effect stores. The one-entry recovery route cannot write and protects availability after a lost acknowledgement. It cannot resolve a fork or stale trust holder. Differential checks cover only admission in a common restricted subset.
