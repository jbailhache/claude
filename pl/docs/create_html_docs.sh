#!/bin/sh
for f in `ls *.md`
do 
    echo "Creating HTML doc $f.html"
    pandoc -s $f -o $f.html
    echo
done

