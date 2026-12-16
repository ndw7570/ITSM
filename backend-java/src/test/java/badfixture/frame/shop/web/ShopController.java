package badfixture.frame.shop.web;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import badfixture.frame.blog.web.BlogThing;
import badfixture.frame.config.Wiring;

@RestController
public class ShopController {

    @GetMapping("/shop")
    public ResponseEntity<Object> shop() {
        return ResponseEntity.ok(new Object[] {new BlogThing(), new Wiring()});
    }
}
